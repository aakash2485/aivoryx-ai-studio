from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import log_audit
from app.models.automation import ConsentPreference
from app.models.crm import Lead, Referral
from app.models.service import BlogPost, CaseStudy, FAQ, PortfolioItem, Service, SiteContent
from app.services.n8n_service import trigger_workflow

router = APIRouter(prefix="/public", tags=["Public Website"])


class ContactLeadRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=180)
    website: Optional[str] = Field(default=None, max_length=300)
    country: str = Field(default="India", max_length=80)
    service_interest: Optional[str] = Field(default=None, max_length=150)
    budget_range: Optional[str] = Field(default=None, max_length=80)
    message: str = Field(default="", max_length=2000)
    source: str = Field(default="website", max_length=60)
    referral_code: Optional[str] = Field(default=None, max_length=64)
    marketing_consent: bool = False
    whatsapp_opt_in: bool = False


class UnsubscribeRequest(BaseModel):
    email: EmailStr
    reason: Optional[str] = Field(default=None, max_length=300)
    email_marketing_opt_in: bool = False
    whatsapp_opt_in: bool = False
    feedback_opt_in: bool = False
    unsubscribed_all: bool = True


def compute_deterministic_lead_score(
    email: str,
    phone: Optional[str],
    company: Optional[str],
    website: Optional[str],
    budget_range: Optional[str],
    service_interest: Optional[str],
    marketing_consent: bool,
) -> tuple[int, dict]:
    score = 10
    breakdown = {"base": 10}
    domain = email.split("@")[-1].lower() if "@" in email else ""
    free_domains = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com"}
    if domain and domain not in free_domains:
        score += 15
        breakdown["business_email"] = 15
    if company:
        score += 12
        breakdown["company_provided"] = 12
    if phone:
        score += 10
        breakdown["phone_provided"] = 10
    if website:
        score += 10
        breakdown["website_provided"] = 10
    if service_interest:
        score += 15
        breakdown["service_selected"] = 15
    if budget_range:
        high_markers = ("5l", "10l", "1,00,000", "2,50,000", "5,00,000", "5k", "10k", "25k", "enterprise", "custom")
        if any(m in budget_range.lower() for m in high_markers):
            score += 20
            breakdown["budget_fit"] = 20
        else:
            score += 10
            breakdown["budget_fit"] = 10
    if marketing_consent:
        score += 8
        breakdown["explicit_opt_in"] = 8
    return min(score, 100), breakdown


@router.get("/overview")
def get_public_overview(db: Session = Depends(get_db)):
    settings = get_settings()
    return {
        "brand": "AIVORYX AI STUDIO",
        "tagline": "Automate Smarter. Market Better. Grow Faster.",
        "counts": {
            "services": db.query(Service).filter(Service.is_active == True).count(),
            "portfolio_blueprints": db.query(PortfolioItem).filter(PortfolioItem.is_published == True).count(),
            "case_studies": db.query(CaseStudy).filter(CaseStudy.is_published == True).count(),
            "blog_posts": db.query(BlogPost).filter(BlogPost.is_published == True).count(),
            "faqs": db.query(FAQ).filter(FAQ.is_published == True).count(),
        },
        "whatsapp_configured": bool(settings.WHATSAPP_BUSINESS_NUMBER),
        "supported_languages": ["en", "hi", "gu"],
        "supported_currencies": ["INR", "USD"],
    }


@router.get("/services")
def list_services(category: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Service).filter(Service.is_active == True)
    if category:
        q = q.filter(Service.category == category)
    items = q.order_by(Service.sort_order.asc(), Service.id.asc()).all()
    return [
        {
            "id": s.id,
            "slug": s.slug,
            "name": s.name,
            "category": s.category,
            "short_description": s.short_description,
            "full_description": s.full_description,
            "icon": s.icon,
            "features": s.features,
            "deliverables": s.deliverables,
            "delivery_timeline": s.delivery_timeline,
            "demo_type": s.demo_type,
            "is_featured": s.is_featured,
        }
        for s in items
    ]


@router.get("/services/{slug}")
def get_service(slug: str, db: Session = Depends(get_db)):
    s = db.query(Service).filter(Service.slug == slug, Service.is_active == True).first()
    if not s:
        raise HTTPException(status_code=404, detail="Service not found.")
    return {
        "id": s.id,
        "slug": s.slug,
        "name": s.name,
        "category": s.category,
        "short_description": s.short_description,
        "full_description": s.full_description,
        "icon": s.icon,
        "features": s.features,
        "deliverables": s.deliverables,
        "delivery_timeline": s.delivery_timeline,
        "demo_type": s.demo_type,
    }


@router.get("/portfolio")
def list_portfolio(category: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(PortfolioItem).filter(PortfolioItem.is_published == True)
    if category:
        q = q.filter(PortfolioItem.category == category)
    return [
        {
            "id": i.id,
            "slug": i.slug,
            "title": i.title,
            "category": i.category,
            "summary": i.summary,
            "tech_stack": i.tech_stack,
            "architecture_notes": i.architecture_notes,
            "is_blueprint": i.is_blueprint,
            "image_url": i.image_url,
            "demo_url": i.demo_url,
        }
        for i in q.order_by(PortfolioItem.id.asc()).all()
    ]


@router.get("/case-studies")
def list_case_studies(industry: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(CaseStudy).filter(CaseStudy.is_published == True)
    if industry:
        q = q.filter(CaseStudy.industry == industry)
    return [
        {
            "id": c.id,
            "slug": c.slug,
            "title": c.title,
            "industry": c.industry,
            "challenge": c.challenge,
            "solution": c.solution,
            "stack_used": c.stack_used,
            "expected_outcomes": c.expected_outcomes,
            "is_blueprint": c.is_blueprint,
        }
        for c in q.order_by(CaseStudy.id.asc()).all()
    ]


@router.get("/blog")
def list_blog_posts(category: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(BlogPost).filter(BlogPost.is_published == True)
    if category:
        q = q.filter(BlogPost.category == category)
    return [
        {
            "id": b.id,
            "slug": b.slug,
            "title": b.title,
            "excerpt": b.excerpt,
            "content": b.content,
            "category": b.category,
            "tags": b.tags,
            "author_name": b.author_name,
            "read_time_minutes": b.read_time_minutes,
            "seo_title": b.seo_title,
            "seo_description": b.seo_description,
            "published_at": b.published_at.isoformat() if b.published_at else None,
        }
        for b in q.order_by(BlogPost.published_at.desc()).all()
    ]


@router.get("/blog/{slug}")
def get_blog_post(slug: str, db: Session = Depends(get_db)):
    b = db.query(BlogPost).filter(BlogPost.slug == slug, BlogPost.is_published == True).first()
    if not b:
        raise HTTPException(status_code=404, detail="Article not found.")
    return {
        "id": b.id,
        "slug": b.slug,
        "title": b.title,
        "excerpt": b.excerpt,
        "content": b.content,
        "category": b.category,
        "tags": b.tags,
        "author_name": b.author_name,
        "read_time_minutes": b.read_time_minutes,
        "seo_title": b.seo_title,
        "seo_description": b.seo_description,
        "published_at": b.published_at.isoformat() if b.published_at else None,
    }


@router.get("/faqs")
def list_faqs(category: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(FAQ).filter(FAQ.is_published == True)
    if category:
        q = q.filter(FAQ.category == category)
    return [
        {"id": f.id, "category": f.category, "question": f.question, "answer": f.answer}
        for f in q.order_by(FAQ.sort_order.asc(), FAQ.id.asc()).all()
    ]


@router.get("/content")
def get_site_content(section: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(SiteContent)
    if section:
        q = q.filter(SiteContent.section == section)
    return {item.key: item.value for item in q.all()}


@router.post("/contact", status_code=201)
async def submit_contact_lead(
    payload: ContactLeadRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    existing = db.query(Lead).filter(Lead.email == email).first()
    score, breakdown = compute_deterministic_lead_score(
        email=email,
        phone=payload.phone,
        company=payload.company,
        website=payload.website,
        budget_range=payload.budget_range,
        service_interest=payload.service_interest,
        marketing_consent=payload.marketing_consent,
    )

    lead = Lead(
        name=payload.name.strip(),
        email=email,
        phone=payload.phone,
        company=payload.company,
        website=payload.website,
        country=payload.country,
        source=payload.source,
        service_interest=payload.service_interest,
        budget_range=payload.budget_range,
        notes=payload.message,
        referral_code=payload.referral_code,
        marketing_consent=payload.marketing_consent,
        lead_score=score,
        score_breakdown=breakdown,
        is_duplicate_flagged=bool(existing),
        stage="new_lead",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)

    # Record referral count
    if payload.referral_code:
        ref = db.query(Referral).filter(Referral.code == payload.referral_code.strip().upper()).first()
        if ref:
            ref.leads_referred += 1
            lead.referred_by = ref.referrer_name
            db.commit()

    # Upsert explicit consent preferences
    pref = db.query(ConsentPreference).filter(ConsentPreference.email == email).first()
    if not pref:
        pref = ConsentPreference(
            email=email,
            phone=payload.phone,
            email_marketing_opt_in=payload.marketing_consent,
            whatsapp_opt_in=payload.whatsapp_opt_in,
            unsubscribed_all=False,
        )
        db.add(pref)
    else:
        if payload.marketing_consent:
            pref.email_marketing_opt_in = True
            pref.unsubscribed_all = False
        if payload.whatsapp_opt_in:
            pref.whatsapp_opt_in = True
    db.commit()

    await trigger_workflow(
        db,
        trigger_event="lead.created",
        payload={
            "lead_id": lead.id,
            "name": lead.name,
            "email": lead.email,
            "company": lead.company,
            "service_interest": lead.service_interest,
            "lead_score": lead.lead_score,
            "source": lead.source,
        },
        recipient_email=lead.email,
    )
    log_audit(db, "lead.public_submit", "lead", lead.id, request=request, details={"source": lead.source})

    return {
        "id": lead.id,
        "message": "Thank you! Your inquiry has been received and saved to our CRM.",
        "lead_score": lead.lead_score,
        "duplicate_detected": bool(existing),
    }


@router.post("/consent/unsubscribe")
def update_consent(payload: UnsubscribeRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    pref = db.query(ConsentPreference).filter(ConsentPreference.email == email).first()
    if not pref:
        pref = ConsentPreference(email=email)
        db.add(pref)
    pref.unsubscribed_all = payload.unsubscribed_all
    pref.email_marketing_opt_in = False if payload.unsubscribed_all else payload.email_marketing_opt_in
    pref.whatsapp_opt_in = False if payload.unsubscribed_all else payload.whatsapp_opt_in
    pref.feedback_opt_in = False if payload.unsubscribed_all else payload.feedback_opt_in
    pref.unsubscribe_reason = payload.reason
    db.commit()
    return {"message": "Your communication preferences have been updated.", "email": email, "unsubscribed_all": pref.unsubscribed_all}


@router.get("/integrations/status")
def public_integration_status():
    """Read-only summary of which external capabilities are configured."""
    status_map = get_settings().integration_status()
    return {k: {"configured": v.get("configured", v.get("link_configured", False))} for k, v in status_map.items()}
