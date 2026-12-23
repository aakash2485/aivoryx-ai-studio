import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.crm import Communication, LEAD_STAGES, Lead, Referral
from app.models.user import User
from app.routers.public import compute_deterministic_lead_score

router = APIRouter(prefix="/crm", tags=["CRM & Lead Pipeline"])
staff_only = require_roles("super_admin", "employee")


class LeadCreatePayload(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    company: Optional[str] = None
    website: Optional[str] = None
    country: str = "India"
    source: str = "manual"
    service_interest: Optional[str] = None
    budget_range: Optional[str] = None
    estimated_value: float = 0.0
    currency: str = "INR"
    stage: str = "new_lead"
    assigned_to_id: Optional[int] = None
    referral_code: Optional[str] = None
    follow_up_at: Optional[datetime] = None
    notes: str = ""
    marketing_consent: bool = False


class LeadUpdatePayload(BaseModel):
    stage: Optional[str] = None
    assigned_to_id: Optional[int] = None
    estimated_value: Optional[float] = None
    follow_up_at: Optional[datetime] = None
    notes: Optional[str] = None
    service_interest: Optional[str] = None


class CommunicationPayload(BaseModel):
    channel: str = "email"
    direction: str = "outbound"
    subject: Optional[str] = None
    body: str


class ReferralCreatePayload(BaseModel):
    referrer_name: str
    referrer_email: EmailStr
    code: str
    reward_percent: float = 10.0


def _serialize_lead(l: Lead) -> dict:
    return {
        "id": l.id,
        "name": l.name,
        "email": l.email,
        "phone": l.phone,
        "company": l.company,
        "website": l.website,
        "country": l.country,
        "source": l.source,
        "service_interest": l.service_interest,
        "budget_range": l.budget_range,
        "estimated_value": l.estimated_value,
        "currency": l.currency,
        "stage": l.stage,
        "lead_score": l.lead_score,
        "score_breakdown": l.score_breakdown,
        "assigned_to_id": l.assigned_to_id,
        "referral_code": l.referral_code,
        "referred_by": l.referred_by,
        "follow_up_at": l.follow_up_at.isoformat() if l.follow_up_at else None,
        "notes": l.notes,
        "marketing_consent": l.marketing_consent,
        "is_duplicate_flagged": l.is_duplicate_flagged,
        "created_at": l.created_at.isoformat() if l.created_at else None,
    }


@router.get("/stages")
def get_stages():
    return LEAD_STAGES


@router.get("/leads")
def list_leads(
    stage: Optional[str] = None,
    search: Optional[str] = None,
    user: User = Depends(staff_only),
    db: Session = Depends(get_db),
):
    q = db.query(Lead)
    if user.role == "employee":
        q = q.filter((Lead.assigned_to_id == user.id) | (Lead.assigned_to_id == None))
    if stage:
        q = q.filter(Lead.stage == stage)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(Lead.name.ilike(pattern) | Lead.email.ilike(pattern) | Lead.company.ilike(pattern))
    leads = q.order_by(Lead.created_at.desc()).all()
    return [_serialize_lead(l) for l in leads]


@router.post("/leads", status_code=201)
def create_lead(payload: LeadCreatePayload, user: User = Depends(staff_only), db: Session = Depends(get_db)):
    if payload.stage not in LEAD_STAGES:
        raise HTTPException(status_code=400, detail=f"Invalid stage. Must be one of {LEAD_STAGES}")
    email = payload.email.lower().strip()
    dup = db.query(Lead).filter(Lead.email == email).first()
    score, breakdown = compute_deterministic_lead_score(
        email, payload.phone, payload.company, payload.website,
        payload.budget_range, payload.service_interest, payload.marketing_consent,
    )
    lead = Lead(**payload.model_dump(exclude={"email"}), email=email, lead_score=score, score_breakdown=breakdown, is_duplicate_flagged=bool(dup))
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return _serialize_lead(lead)


@router.patch("/leads/{lead_id}")
def update_lead(lead_id: int, payload: LeadUpdatePayload, user: User = Depends(staff_only), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    data = payload.model_dump(exclude_unset=True)
    if "stage" in data and data["stage"] not in LEAD_STAGES:
        raise HTTPException(status_code=400, detail="Invalid pipeline stage.")
    previous_stage = lead.stage
    for k, v in data.items():
        setattr(lead, k, v)
    if data.get("stage") == "won" and previous_stage != "won" and lead.referral_code:
        ref = db.query(Referral).filter(Referral.code == lead.referral_code.upper()).first()
        if ref:
            ref.conversions += 1
    db.commit()
    db.refresh(lead)
    return _serialize_lead(lead)


@router.delete("/leads/{lead_id}")
def delete_lead(lead_id: int, user: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    db.delete(lead)
    db.commit()
    return {"deleted": True}


@router.get("/leads/{lead_id}/communications")
def get_lead_communications(lead_id: int, user: User = Depends(staff_only), db: Session = Depends(get_db)):
    rows = db.query(Communication).filter(Communication.lead_id == lead_id).order_by(Communication.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "channel": r.channel,
            "direction": r.direction,
            "subject": r.subject,
            "body": r.body,
            "sender_id": r.sender_id,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/leads/{lead_id}/communications", status_code=201)
def add_lead_communication(lead_id: int, payload: CommunicationPayload, user: User = Depends(staff_only), db: Session = Depends(get_db)):
    if not db.get(Lead, lead_id):
        raise HTTPException(status_code=404, detail="Lead not found.")
    c = Communication(lead_id=lead_id, sender_id=user.id, **payload.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "channel": c.channel, "body": c.body}


@router.get("/analytics")
def crm_analytics(user: User = Depends(staff_only), db: Session = Depends(get_db)):
    total = db.query(Lead).count()
    won = db.query(Lead).filter(Lead.stage == "won").count()
    duplicates = db.query(Lead).filter(Lead.is_duplicate_flagged == True).count()
    avg_score = db.query(func.coalesce(func.avg(Lead.lead_score), 0.0)).scalar()
    by_stage = {s: 0 for s in LEAD_STAGES}
    for s, cnt in db.query(Lead.stage, func.count(Lead.id)).group_by(Lead.stage).all():
        by_stage[s] = cnt
    by_source = {src: cnt for src, cnt in db.query(Lead.source, func.count(Lead.id)).group_by(Lead.source).all()}
    return {
        "total_leads": total,
        "won_leads": won,
        "conversion_rate": round((won / total) * 100, 2) if total else 0.0,
        "duplicate_flagged": duplicates,
        "average_lead_score": round(float(avg_score or 0.0), 1),
        "by_stage": by_stage,
        "by_source": by_source,
    }


@router.get("/referrals")
def list_referrals(user: User = Depends(staff_only), db: Session = Depends(get_db)):
    return [
        {
            "id": r.id,
            "referrer_name": r.referrer_name,
            "referrer_email": r.referrer_email,
            "code": r.code,
            "reward_percent": r.reward_percent,
            "leads_referred": r.leads_referred,
            "conversions": r.conversions,
        }
        for r in db.query(Referral).order_by(Referral.created_at.desc()).all()
    ]


@router.post("/referrals", status_code=201)
def create_referral(payload: ReferralCreatePayload, user: User = Depends(staff_only), db: Session = Depends(get_db)):
    code = payload.code.strip().upper()
    if db.query(Referral).filter(Referral.code == code).first():
        raise HTTPException(status_code=409, detail="Referral code already exists.")
    r = Referral(referrer_name=payload.referrer_name, referrer_email=payload.referrer_email, code=code, reward_percent=payload.reward_percent)
    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "code": r.code}


@router.post("/leads/import-csv")
async def import_leads_csv(file: UploadFile = File(...), user: User = Depends(staff_only), db: Session = Depends(get_db)):
    raw = (await file.read()).decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    imported = 0
    duplicates = 0
    for row in reader:
        email = (row.get("email") or "").strip().lower()
        name = (row.get("name") or "").strip()
        if not email or not name:
            continue
        exists = db.query(Lead).filter(Lead.email == email).first() is not None
        if exists:
            duplicates += 1
        score, breakdown = compute_deterministic_lead_score(
            email=email,
            phone=row.get("phone"),
            company=row.get("company"),
            website=row.get("website"),
            budget_range=row.get("budget_range"),
            service_interest=row.get("service_interest"),
            marketing_consent=False,
        )
        db.add(
            Lead(
                name=name,
                email=email,
                phone=row.get("phone"),
                company=row.get("company"),
                country=row.get("country") or "India",
                source="csv",
                service_interest=row.get("service_interest"),
                budget_range=row.get("budget_range"),
                stage="new_lead",
                lead_score=score,
                score_breakdown=breakdown,
                is_duplicate_flagged=exists,
                marketing_consent=False,
            )
        )
        imported += 1
    db.commit()
    return {"imported": imported, "duplicates_flagged": duplicates}


@router.get("/leads/export-csv")
def export_leads_csv(user: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "name", "email", "phone", "company", "country", "source", "service_interest", "stage", "lead_score", "estimated_value", "currency", "marketing_consent", "duplicate"])
    for l in leads:
        writer.writerow([l.id, l.name, l.email, l.phone, l.company, l.country, l.source, l.service_interest, l.stage, l.lead_score, l.estimated_value, l.currency, l.marketing_consent, l.is_duplicate_flagged])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=aivoryx_leads.csv"},
    )
