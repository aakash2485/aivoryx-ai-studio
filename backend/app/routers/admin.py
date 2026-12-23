from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import hash_password, log_audit, require_roles
from app.models.automation import AutomationExecution, AutomationWorkflow
from app.models.booking import Appointment
from app.models.crm import Campaign, Lead, Quotation, SupportTicket
from app.models.payment import Invoice, Payment
from app.models.project import DailyReport, Holiday, Project, Task, TimeLog
from app.models.service import BlogPost, FAQ, Service, SiteContent
from app.models.user import AuditLog, User
from app.routers.auth import serialize_user

router = APIRouter(prefix="/admin", tags=["Super Admin Panel"])
admin_only = require_roles("super_admin")


class CreateUserPayload(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = Field(pattern="^(super_admin|client|employee)$")
    company: Optional[str] = None
    phone: Optional[str] = None
    job_title: Optional[str] = None


class UpdateUserRolePayload(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(super_admin|client|employee)$")
    is_active: Optional[bool] = None
    job_title: Optional[str] = None


class ServicePayload(BaseModel):
    slug: str
    name: str
    category: str = "AI & Automation"
    short_description: str
    full_description: str
    icon: str = "sparkles"
    features: list = []
    deliverables: list = []
    delivery_timeline: str = "2–4 weeks"
    demo_type: Optional[str] = None
    is_featured: bool = True
    is_active: bool = True
    sort_order: int = 0


class ProjectPayload(BaseModel):
    title: str
    description: str = ""
    client_id: int
    manager_id: Optional[int] = None
    service_slug: Optional[str] = None
    status: str = "planning"
    progress_percent: int = Field(default=0, ge=0, le=100)
    budget: float = 0.0
    currency: str = "INR"
    start_date: Optional[date] = None
    due_date: Optional[date] = None


class TaskPayload(BaseModel):
    project_id: int
    assigned_to_id: Optional[int] = None
    title: str
    description: str = ""
    status: str = "todo"
    priority: str = "medium"
    due_date: Optional[date] = None
    estimated_hours: float = 0.0


class CampaignPayload(BaseModel):
    name: str
    channel: str = "email"
    status: str = "draft"
    budget: float = 0.0
    currency: str = "INR"
    target_audience: str = ""
    content_draft: str = ""
    consent_verified: bool = True


class BlogPayload(BaseModel):
    slug: str
    title: str
    excerpt: str
    content: str
    category: str = "AI Automation"
    tags: list = []
    read_time_minutes: int = 5
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None
    is_published: bool = True


class HolidayPayload(BaseModel):
    holiday_date: date
    name: str
    employee_id: Optional[int] = None


@router.get("/analytics")
def get_admin_analytics(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    total_leads = db.query(Lead).count()
    won_leads = db.query(Lead).filter(Lead.stage == "won").count()
    paid_inr = (
        db.query(func.coalesce(func.sum(Payment.amount), 0.0))
        .filter(Payment.status == "verified", Payment.currency == "INR")
        .scalar()
    )
    paid_usd = (
        db.query(func.coalesce(func.sum(Payment.amount), 0.0))
        .filter(Payment.status == "verified", Payment.currency == "USD")
        .scalar()
    )
    stage_rows = db.query(Lead.stage, func.count(Lead.id)).group_by(Lead.stage).all()
    stage_breakdown = {stage: count for stage, count in stage_rows}
    return {
        "users": {
            "total": db.query(User).count(),
            "clients": db.query(User).filter(User.role == "client").count(),
            "employees": db.query(User).filter(User.role == "employee").count(),
            "admins": db.query(User).filter(User.role == "super_admin").count(),
        },
        "leads": {
            "total": total_leads,
            "won": won_leads,
            "conversion_rate_percent": round((won_leads / total_leads) * 100, 2) if total_leads else 0.0,
            "by_stage": stage_breakdown,
        },
        "projects": {
            "total": db.query(Project).count(),
            "active": db.query(Project).filter(Project.status.in_(["planning", "in_progress", "review"])).count(),
            "completed": db.query(Project).filter(Project.status == "completed").count(),
        },
        "revenue": {
            "verified_inr": float(paid_inr or 0.0),
            "verified_usd": float(paid_usd or 0.0),
            "open_invoices": db.query(Invoice).filter(Invoice.status.in_(["unpaid", "pending_payment", "overdue"])).count(),
        },
        "operations": {
            "meetings_upcoming": db.query(Appointment).filter(Appointment.status.in_(["confirmed", "rescheduled"])).count(),
            "open_tickets": db.query(SupportTicket).filter(SupportTicket.status.in_(["open", "in_progress"])).count(),
            "pending_quotes": db.query(Quotation).filter(Quotation.status == "draft_estimate").count(),
            "pending_automation_approvals": db.query(AutomationExecution).filter(AutomationExecution.status == "pending_approval").count(),
            "active_workflows": db.query(AutomationWorkflow).filter(AutomationWorkflow.is_enabled == True).count(),
        },
        "integrations": get_settings().integration_status(),
    }


@router.get("/users")
def list_users(role: Optional[str] = None, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    return [serialize_user(u) for u in q.order_by(User.created_at.desc()).all()]


@router.post("/users", status_code=201)
def create_user(payload: CreateUserPayload, request: Request, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    new_user = User(
        email=email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        company=payload.company,
        phone=payload.phone,
        job_title=payload.job_title,
        is_email_verified=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    log_audit(db, "admin.create_user", "user", new_user.id, user_id=user.id, request=request, details={"role": new_user.role})
    return serialize_user(new_user)


@router.patch("/users/{target_id}")
def update_user(target_id: int, payload: UpdateUserRolePayload, request: Request, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    target = db.get(User, target_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(target, k, v)
    db.commit()
    log_audit(db, "admin.update_user", "user", target_id, user_id=user.id, request=request)
    return serialize_user(target)


@router.post("/services", status_code=201)
def create_service(payload: ServicePayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    svc = Service(**payload.model_dump())
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return {"id": svc.id, "slug": svc.slug, "name": svc.name}


@router.delete("/services/{service_id}")
def delete_service(service_id: int, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    svc = db.get(Service, service_id)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    db.delete(svc)
    db.commit()
    return {"deleted": True}


@router.get("/projects")
def list_all_projects(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    items = db.query(Project).order_by(Project.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "description": p.description,
            "client_id": p.client_id,
            "manager_id": p.manager_id,
            "status": p.status,
            "progress_percent": p.progress_percent,
            "budget": p.budget,
            "currency": p.currency,
            "due_date": p.due_date.isoformat() if p.due_date else None,
        }
        for p in items
    ]


@router.post("/projects", status_code=201)
def create_project(payload: ProjectPayload, request: Request, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    p = Project(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    log_audit(db, "admin.create_project", "project", p.id, user_id=user.id, request=request)
    return {"id": p.id, "title": p.title, "status": p.status}


@router.patch("/projects/{project_id}")
def update_project(project_id: int, status: Optional[str] = None, progress_percent: Optional[int] = None, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found.")
    if status:
        p.status = status
    if progress_percent is not None:
        p.progress_percent = max(0, min(100, progress_percent))
    db.commit()
    return {"id": p.id, "status": p.status, "progress_percent": p.progress_percent}


@router.post("/tasks", status_code=201)
def create_task(payload: TaskPayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    t = Task(**payload.model_dump())
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title, "status": t.status}


@router.get("/quotations")
def list_quotations(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    quotes = db.query(Quotation).order_by(Quotation.created_at.desc()).all()
    return [
        {
            "id": q.id,
            "quote_number": q.quote_number,
            "title": q.title,
            "client_id": q.client_id,
            "total_amount": q.total_amount,
            "currency": q.currency,
            "is_ai_estimated": q.is_ai_estimated,
            "status": q.status,
            "line_items": q.line_items,
            "notes": q.notes,
            "created_at": q.created_at.isoformat() if q.created_at else None,
        }
        for q in quotes
    ]


@router.post("/quotations/{quote_id}/approve")
def approve_quotation(quote_id: int, request: Request, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    q = db.get(Quotation, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail="Quotation not found.")
    q.status = "final_offer"
    q.approved_by_id = user.id
    q.approved_at = datetime.now(timezone.utc)
    db.commit()
    log_audit(db, "admin.approve_quotation", "quotation", q.id, user_id=user.id, request=request)
    return {"id": q.id, "status": q.status, "approved_at": q.approved_at.isoformat()}


@router.get("/campaigns")
def list_campaigns(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    items = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "channel": c.channel,
            "status": c.status,
            "budget": c.budget,
            "currency": c.currency,
            "target_audience": c.target_audience,
            "consent_verified": c.consent_verified,
        }
        for c in items
    ]


@router.post("/campaigns", status_code=201)
def create_campaign(payload: CampaignPayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    c = Campaign(**payload.model_dump(), created_by_id=user.id)
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "name": c.name, "status": c.status}


@router.post("/blog", status_code=201)
def create_blog_post(payload: BlogPayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    post = BlogPost(**payload.model_dump())
    db.add(post)
    db.commit()
    db.refresh(post)
    return {"id": post.id, "slug": post.slug}


@router.post("/holidays", status_code=201)
def add_holiday(payload: HolidayPayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    h = Holiday(**payload.model_dump())
    db.add(h)
    db.commit()
    db.refresh(h)
    return {"id": h.id, "holiday_date": h.holiday_date.isoformat(), "name": h.name}


@router.get("/daily-reports")
def list_employee_reports(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    reports = db.query(DailyReport).order_by(DailyReport.report_date.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "employee_id": r.employee_id,
            "report_date": r.report_date.isoformat(),
            "summary": r.summary,
            "completed_tasks": r.completed_tasks,
            "blockers": r.blockers,
            "hours_logged": r.hours_logged,
        }
        for r in reports
    ]


@router.get("/tickets")
def list_all_tickets(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    items = db.query(SupportTicket).order_by(SupportTicket.created_at.desc()).all()
    return [
        {
            "id": t.id,
            "client_id": t.client_id,
            "subject": t.subject,
            "priority": t.priority,
            "status": t.status,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in items
    ]


@router.get("/audit-logs")
def list_audit_logs(limit: int = 100, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 500)).all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "ip_address": l.ip_address,
            "details": l.details,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]


@router.put("/content/{key}")
def upsert_site_content(key: str, section: str, value: dict, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    item = db.query(SiteContent).filter(SiteContent.key == key).first()
    if not item:
        item = SiteContent(key=key, section=section, value=value)
        db.add(item)
    else:
        item.section = section
        item.value = value
    db.commit()
    return {"key": item.key, "section": item.section, "value": item.value}
