from datetime import date, datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, log_audit, require_roles
from app.models.payment import DiscountCode, Invoice, Payment
from app.models.user import User
from app.services.n8n_service import trigger_workflow


router = APIRouter(prefix="/payments", tags=["Manual Payments & Invoices"])
admin_only = require_roles("super_admin")


class CreateInvoicePayload(BaseModel):
    client_id: int
    project_id: Optional[int] = None
    title: str
    payment_type: str = Field(default="one_time", pattern="^(one_time|advance|milestone|subscription)$")
    line_items: list[dict] = []
    subtotal: float = Field(gt=0)
    discount_code: Optional[str] = None
    tax_percent: float = Field(default=18.0, ge=0.0, le=50.0)
    currency: str = Field(default="INR", pattern="^(INR|USD)$")
    due_date: Optional[date] = None


class CreateDiscountPayload(BaseModel):
    code: str
    discount_type: str = Field(default="percent", pattern="^(percent|fixed)$")
    discount_value: float = Field(gt=0)
    currency: str = "INR"
    max_uses: Optional[int] = None


class MarkPaidPayload(BaseModel):
    payment_method: str = Field(default="manual", pattern="^(manual|bank_transfer|upi|cash|cheque|other)$")
    reference: Optional[str] = None
    notes: Optional[str] = None


@router.post("/discounts", status_code=201)
def create_discount_code(payload: CreateDiscountPayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    code = payload.code.strip().upper()
    if db.query(DiscountCode).filter(DiscountCode.code == code).first():
        raise HTTPException(status_code=409, detail="Discount code already exists.")
    dc = DiscountCode(**payload.model_dump(exclude={"code"}), code=code)
    db.add(dc)
    db.commit()
    db.refresh(dc)
    return {"id": dc.id, "code": dc.code}


@router.post("/invoices", status_code=201)
def create_invoice(payload: CreateInvoicePayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    discount_amount = 0.0
    applied_code = None
    if payload.discount_code:
        dc = db.query(DiscountCode).filter(
            DiscountCode.code == payload.discount_code.strip().upper(),
            DiscountCode.is_active == True,
        ).first()
        if not dc:
            raise HTTPException(status_code=404, detail="Invalid or inactive discount code.")
        if dc.max_uses is not None and dc.used_count >= dc.max_uses:
            raise HTTPException(status_code=400, detail="Discount code usage limit reached.")
        discount_amount = payload.subtotal * (dc.discount_value / 100.0) if dc.discount_type == "percent" else min(payload.subtotal, dc.discount_value)
        dc.used_count += 1
        applied_code = dc.code

    taxable = max(0.0, payload.subtotal - discount_amount)
    tax_amount = round(taxable * (payload.tax_percent / 100.0), 2)
    total = round(taxable + tax_amount, 2)
    inv = Invoice(
        invoice_number=f"INV-{uuid.uuid4().hex[:8].upper()}",
        client_id=payload.client_id,
        project_id=payload.project_id,
        title=payload.title,
        payment_type=payload.payment_type,
        line_items=payload.line_items,
        subtotal=payload.subtotal,
        discount_code=applied_code,
        discount_amount=round(discount_amount, 2),
        tax_amount=tax_amount,
        total_amount=total,
        currency=payload.currency,
        due_date=payload.due_date,
        status="unpaid",
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return {
        "id": inv.id,
        "invoice_number": inv.invoice_number,
        "subtotal": inv.subtotal,
        "discount_amount": inv.discount_amount,
        "tax_amount": inv.tax_amount,
        "total_amount": inv.total_amount,
        "currency": inv.currency,
        "status": inv.status,
    }


@router.get("/invoices")
def list_invoices(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Invoice)
    if user.role != "super_admin":
        q = q.filter(Invoice.client_id == user.id)
    rows = q.order_by(Invoice.created_at.desc()).all()
    return [
        {
            "id": i.id,
            "invoice_number": i.invoice_number,
            "client_id": i.client_id,
            "title": i.title,
            "payment_type": i.payment_type,
            "subtotal": i.subtotal,
            "discount_amount": i.discount_amount,
            "tax_amount": i.tax_amount,
            "total_amount": i.total_amount,
            "currency": i.currency,
            "status": i.status,
            "due_date": i.due_date.isoformat() if i.due_date else None,
            "paid_at": i.paid_at.isoformat() if i.paid_at else None,
        }
        for i in rows
    ]


@router.patch("/invoices/{invoice_id}/mark-paid")
async def mark_invoice_paid(invoice_id: int, payload: MarkPaidPayload, request: Request, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    inv = db.get(Invoice, invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    if inv.status == "paid":
        raise HTTPException(status_code=400, detail="Invoice is already paid.")

    inv.status = "paid"
    inv.paid_at = datetime.now(timezone.utc)
    payment = Payment(
        invoice_id=inv.id,
        client_id=inv.client_id,
        gateway="manual",
        payment_method=payload.payment_method,
        gateway_order_id=payload.reference,
        gateway_payment_id=payload.reference,
        amount=inv.total_amount,
        currency=inv.currency,
        status="verified",
        verified_via_webhook=False,
        raw_metadata={"reference": payload.reference, "notes": payload.notes, "recorded_by": user.id},
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    log_audit(
        db,
        "invoice.mark_paid_manual",
        "invoice",
        inv.id,
        user_id=user.id,
        request=request,
        details={"payment_method": payload.payment_method, "reference": payload.reference, "payment_id": payment.id},
    )
    await trigger_workflow(db, "payment.verified", {"payment_id": payment.id, "amount": payment.amount, "currency": payment.currency, "gateway": "manual", "payment_method": payload.payment_method})
    return {"id": inv.id, "status": inv.status, "paid_at": inv.paid_at, "payment_id": payment.id}


@router.get("/history")
def payment_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Payment)
    if user.role != "super_admin":
        q = q.filter(Payment.client_id == user.id)
    rows = q.order_by(Payment.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "invoice_id": p.invoice_id,
            "gateway": p.gateway,
            "payment_method": p.payment_method,
            "reference": p.gateway_order_id,
            "amount": p.amount,
            "currency": p.currency,
            "status": p.status,
            "verified_via_webhook": p.verified_via_webhook,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]
