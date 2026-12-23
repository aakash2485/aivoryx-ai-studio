import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.booking import Appointment
from app.models.crm import Communication, Document, Quotation, SupportTicket, TicketMessage
from app.models.payment import Invoice, Payment
from app.models.project import Deliverable, Milestone, Project
from app.models.user import User
from app.services.storage_service import save_uploaded_file

router = APIRouter(prefix="/client", tags=["Client Panel"])
client_or_admin = require_roles("client", "super_admin")


class QuoteRequestPayload(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    service_scope: list[str] = []
    notes: str = ""
    currency: str = Field(default="INR", pattern="^(INR|USD)$")


class TicketPayload(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=3000)
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    project_id: Optional[int] = None


class MessagePayload(BaseModel):
    project_id: Optional[int] = None
    subject: Optional[str] = None
    body: str = Field(min_length=1, max_length=3000)


@router.get("/overview")
def client_overview(user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    projects = db.query(Project).filter(Project.client_id == user.id).all()
    quotes = db.query(Quotation).filter(Quotation.client_id == user.id).all()
    invoices = db.query(Invoice).filter(Invoice.client_id == user.id).all()
    tickets = db.query(SupportTicket).filter(SupportTicket.client_id == user.id).all()
    meetings = db.query(Appointment).filter(
        (Appointment.client_id == user.id) | (Appointment.attendee_email == user.email)
    ).order_by(Appointment.start_time_utc.asc()).all()
    docs = db.query(Document).filter(Document.owner_id == user.id).order_by(Document.created_at.desc()).all()
    return {
        "counts": {
            "projects": len(projects),
            "quotations": len(quotes),
            "open_invoices": sum(1 for i in invoices if i.status != "paid"),
            "open_tickets": sum(1 for t in tickets if t.status in ("open", "in_progress")),
            "meetings": len(meetings),
            "documents": len(docs),
        },
        "projects": [
            {
                "id": p.id,
                "title": p.title,
                "description": p.description,
                "status": p.status,
                "progress_percent": p.progress_percent,
                "budget": p.budget,
                "currency": p.currency,
                "due_date": p.due_date.isoformat() if p.due_date else None,
            }
            for p in projects
        ],
        "quotations": [
            {
                "id": q.id,
                "quote_number": q.quote_number,
                "title": q.title,
                "status": q.status,
                "is_ai_estimated": q.is_ai_estimated,
                "total_amount": q.total_amount,
                "currency": q.currency,
                "notes": q.notes,
                "created_at": q.created_at.isoformat() if q.created_at else None,
            }
            for q in quotes
        ],
        "invoices": [
            {
                "id": i.id,
                "invoice_number": i.invoice_number,
                "title": i.title,
                "total_amount": i.total_amount,
                "currency": i.currency,
                "status": i.status,
                "payment_type": i.payment_type,
                "due_date": i.due_date.isoformat() if i.due_date else None,
            }
            for i in invoices
        ],
        "tickets": [
            {
                "id": t.id,
                "subject": t.subject,
                "description": t.description,
                "priority": t.priority,
                "status": t.status,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in tickets
        ],
        "meetings": [
            {
                "id": m.id,
                "service_topic": m.service_topic,
                "duration_minutes": m.duration_minutes,
                "start_time_utc": m.start_time_utc.isoformat(),
                "attendee_timezone": m.attendee_timezone,
                "status": m.status,
                "google_meet_link": m.google_meet_link,
                "calendar_sync_status": m.calendar_sync_status,
            }
            for m in meetings
        ],
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "file_name": d.file_name,
                "file_url": d.file_url,
                "storage_provider": d.storage_provider,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ],
    }


@router.get("/projects/{project_id}/details")
def client_project_details(project_id: int, user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    p = db.get(Project, project_id)
    if not p or (user.role != "super_admin" and p.client_id != user.id):
        raise HTTPException(status_code=404, detail="Project not found.")
    milestones = db.query(Milestone).filter(Milestone.project_id == p.id).all()
    deliverables = db.query(Deliverable).filter(Deliverable.project_id == p.id).all()
    messages = db.query(Communication).filter(Communication.project_id == p.id).order_by(Communication.created_at.asc()).all()
    return {
        "project": {"id": p.id, "title": p.title, "status": p.status, "progress_percent": p.progress_percent},
        "milestones": [{"id": m.id, "title": m.title, "amount": m.amount, "status": m.status} for m in milestones],
        "deliverables": [{"id": d.id, "title": d.title, "file_url": d.file_url, "status": d.status} for d in deliverables],
        "messages": [{"id": c.id, "body": c.body, "sender_id": c.sender_id, "created_at": c.created_at.isoformat()} for c in messages],
    }


@router.post("/quotations/request", status_code=201)
def request_quotation(payload: QuoteRequestPayload, user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    quote = Quotation(
        quote_number=f"QT-{uuid.uuid4().hex[:8].upper()}",
        client_id=user.id,
        title=payload.title,
        service_scope=payload.service_scope,
        notes=payload.notes,
        currency=payload.currency,
        status="draft_estimate",
        is_ai_estimated=False,
    )
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return {"id": quote.id, "quote_number": quote.quote_number, "status": quote.status}


@router.post("/tickets", status_code=201)
def create_ticket(payload: TicketPayload, user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    t = SupportTicket(
        client_id=user.id,
        project_id=payload.project_id,
        subject=payload.subject,
        description=payload.description,
        priority=payload.priority,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "subject": t.subject, "status": t.status}


@router.post("/tickets/{ticket_id}/reply")
def reply_ticket(ticket_id: int, message: str, user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    t = db.get(SupportTicket, ticket_id)
    if not t or (user.role != "super_admin" and t.client_id != user.id):
        raise HTTPException(status_code=404, detail="Ticket not found.")
    tm = TicketMessage(ticket_id=t.id, sender_id=user.id, message=message)
    db.add(tm)
    db.commit()
    return {"id": tm.id, "message": tm.message}


@router.post("/messages", status_code=201)
def send_team_message(payload: MessagePayload, user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    msg = Communication(
        project_id=payload.project_id,
        sender_id=user.id,
        channel="portal",
        direction="inbound",
        subject=payload.subject,
        body=payload.body,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {"id": msg.id, "body": msg.body}


@router.post("/documents", status_code=201)
async def upload_document(
    title: str = Form(...),
    project_id: Optional[int] = Form(default=None),
    file: UploadFile = File(...),
    user: User = Depends(client_or_admin),
    db: Session = Depends(get_db),
):
    url, safe_name, provider, size_bytes = await save_uploaded_file(file, folder="documents")
    doc = Document(
        owner_id=user.id,
        project_id=project_id,
        title=title,
        file_name=safe_name,
        file_url=url,
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=size_bytes,
        storage_provider=provider,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"id": doc.id, "title": doc.title, "file_url": doc.file_url, "storage_provider": provider}


@router.get("/payments")
def list_client_payments(user: User = Depends(client_or_admin), db: Session = Depends(get_db)):
    payments = db.query(Payment).filter(Payment.client_id == user.id).order_by(Payment.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "invoice_id": p.invoice_id,
            "gateway": p.gateway,
            "amount": p.amount,
            "currency": p.currency,
            "status": p.status,
            "verified_via_webhook": p.verified_via_webhook,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in payments
    ]
