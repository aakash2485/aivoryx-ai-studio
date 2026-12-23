import ipaddress
import re
import socket
import uuid
from typing import Optional
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_optional_user
from app.models.ai import AIConversation, AIMessage, ROICalculation, WebsiteAudit
from app.models.crm import Lead, Quotation
from app.models.user import User
from app.routers.public import compute_deterministic_lead_score
from app.services.gemini_service import generate_gemini_response

router = APIRouter(prefix="/ai", tags=["AI Studio (Google Gemini)"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    session_key: str = Field(default="default", max_length=120)
    tool_type: str = Field(default="chatbot", pattern="^(chatbot|consultant|marketing)$")
    language: str = Field(default="en", pattern="^(en|hi|gu)$")
    conversation_id: Optional[int] = None


class QuoteGenRequest(BaseModel):
    project_title: str = Field(min_length=3, max_length=200)
    services: list[str] = Field(min_length=1)
    requirements: str = Field(min_length=10, max_length=3000)
    currency: str = Field(default="INR", pattern="^(INR|USD)$")
    language: str = Field(default="en", pattern="^(en|hi|gu)$")


class AuditRequest(BaseModel):
    url: str = Field(min_length=4, max_length=400)
    language: str = Field(default="en", pattern="^(en|hi|gu)$")


class ContentGenRequest(BaseModel):
    content_type: str = Field(min_length=2, max_length=80)  # blog | ad_copy | email | whatsapp | social_post | landing_hero
    topic: str = Field(min_length=3, max_length=500)
    audience: str = Field(default="Business owners and decision makers", max_length=250)
    tone: str = Field(default="professional and persuasive", max_length=100)
    language: str = Field(default="en", pattern="^(en|hi|gu)$")


class LeadScoreAIRequest(BaseModel):
    lead_id: Optional[int] = None
    email: str = "lead@example.com"
    phone: Optional[str] = None
    company: Optional[str] = None
    website: Optional[str] = None
    budget_range: Optional[str] = None
    service_interest: Optional[str] = None
    marketing_consent: bool = False
    notes: str = ""
    language: str = Field(default="en", pattern="^(en|hi|gu)$")


class ROIRequest(BaseModel):
    monthly_leads: int = Field(gt=0, le=1000000)
    avg_deal_value: float = Field(gt=0)
    current_conversion_rate: float = Field(ge=0.0, le=100.0)
    hours_saved_per_week: float = Field(ge=0.0, le=500.0)
    hourly_cost: float = Field(ge=0.0)
    projected_lift_percent: float = Field(ge=0.0, le=500.0)
    monthly_service_cost: float = Field(ge=0.0)
    currency: str = Field(default="INR", pattern="^(INR|USD)$")


def _validate_public_http_url(raw_url: str) -> str:
    """Prevent SSRF by ensuring URL is http/https and does not resolve to private/loopback IPs."""
    url = raw_url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Please enter a valid HTTP or HTTPS website URL.")
    hostname = parsed.hostname.lower()
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        raise HTTPException(status_code=400, detail="Internal or localhost URLs cannot be audited.")
    try:
        ip_str = socket.gethostbyname(hostname)
        ip = ipaddress.ip_address(ip_str)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise HTTPException(status_code=400, detail="Private or reserved network addresses cannot be audited.")
    except socket.gaierror:
        pass  # Let httpx surface clean DNS error
    return url


@router.get("/status")
def ai_status():
    settings = get_settings()
    return {
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "model": settings.GEMINI_MODEL,
        "tools": [
            "chatbot", "consultant", "quote_generator", "website_audit",
            "content_generator", "marketing_assistant", "lead_scoring", "roi_calculator",
        ],
        "note": (
            "Live Google Gemini API enabled."
            if settings.GEMINI_API_KEY
            else "Set GEMINI_API_KEY in .env to enable live Gemini responses. ROI Calculator and deterministic Lead Scoring work immediately."
        ),
    }


@router.post("/chat")
async def ai_chat(
    payload: ChatRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    conv = None
    if payload.conversation_id:
        conv = db.get(AIConversation, payload.conversation_id)
        if conv and user and conv.user_id and conv.user_id != user.id and user.role != "super_admin":
            raise HTTPException(status_code=403, detail="Access denied to conversation.")
    if not conv:
        conv = AIConversation(
            user_id=user.id if user else None,
            session_key=payload.session_key,
            tool_type=payload.tool_type,
            title=payload.message[:60],
            language=payload.language,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    history_rows = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conv.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in history_rows]

    db.add(AIMessage(conversation_id=conv.id, role="user", content=payload.message))
    db.commit()

    result = await generate_gemini_response(
        prompt=payload.message,
        task_type=payload.tool_type,
        language=payload.language,
        history=history,
    )
    if not result.configured:
        return {
            "conversation_id": conv.id,
            "configured": False,
            "reply": None,
            "error": result.error,
            "required_env": ["GEMINI_API_KEY"],
        }
    if result.error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=result.error)

    db.add(AIMessage(conversation_id=conv.id, role="assistant", content=result.text or "", model_used=result.model))
    db.commit()
    return {
        "conversation_id": conv.id,
        "configured": True,
        "model": result.model,
        "reply": result.text,
    }


@router.get("/history")
def get_chat_history(
    session_key: str = "default",
    tool_type: Optional[str] = None,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(AIConversation)
    if user:
        q = q.filter((AIConversation.user_id == user.id) | (AIConversation.session_key == session_key))
    else:
        q = q.filter(AIConversation.session_key == session_key)
    if tool_type:
        q = q.filter(AIConversation.tool_type == tool_type)
    convs = q.order_by(AIConversation.updated_at.desc()).limit(25).all()
    out = []
    for c in convs:
        msgs = db.query(AIMessage).filter(AIMessage.conversation_id == c.id).order_by(AIMessage.created_at.asc()).all()
        out.append(
            {
                "id": c.id,
                "tool_type": c.tool_type,
                "title": c.title,
                "language": c.language,
                "messages": [
                    {"id": m.id, "role": m.role, "content": m.content, "model_used": m.model_used, "created_at": m.created_at.isoformat()}
                    for m in msgs
                ],
            }
        )
    return out


@router.delete("/history/{conversation_id}")
def clear_chat_conversation(
    conversation_id: int,
    session_key: str = "default",
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    conv = db.get(AIConversation, conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if user and conv.user_id and conv.user_id != user.id and user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized.")
    if not user and conv.session_key != session_key:
        raise HTTPException(status_code=403, detail="Not authorized.")
    db.delete(conv)
    db.commit()
    return {"cleared": True, "conversation_id": conversation_id}


@router.delete("/history")
def clear_all_history(
    session_key: str = "default",
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(AIConversation)
    if user:
        q = q.filter(AIConversation.user_id == user.id)
    else:
        q = q.filter(AIConversation.session_key == session_key, AIConversation.user_id == None)
    count = q.delete()
    db.commit()
    return {"cleared_conversations": count}


@router.post("/quote-generator")
async def ai_quote_generator(
    payload: QuoteGenRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    prompt = (
        f"Project Title: {payload.project_title}\n"
        f"Selected Services: {', '.join(payload.services)}\n"
        f"Currency: {payload.currency}\n"
        f"Requirements: {payload.requirements}\n"
        "Generate a structured draft scope, phase breakdown, and non-binding estimated range. "
        "Note clearly that AIVORYX Admin approval is required before this becomes a final offer."
    )
    result = await generate_gemini_response(prompt, task_type="quote", language=payload.language)
    if not result.configured:
        return {
            "configured": False,
            "error": result.error,
            "required_env": ["GEMINI_API_KEY"],
            "note": "No quotation was fabricated. Configure GEMINI_API_KEY or submit a manual quote request from the Client Portal.",
        }
    if result.error:
        raise HTTPException(status_code=502, detail=result.error)

    quote = Quotation(
        quote_number=f"AI-EST-{uuid.uuid4().hex[:6].upper()}",
        client_id=user.id if user else None,
        title=payload.project_title,
        service_scope=payload.services,
        notes=result.text or "",
        currency=payload.currency,
        is_ai_estimated=True,
        status="draft_estimate",  # Must be approved by Admin before final_offer
    )
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return {
        "configured": True,
        "quote_id": quote.id,
        "quote_number": quote.quote_number,
        "status": quote.status,
        "requires_admin_approval": True,
        "estimate_markdown": result.text,
        "model": result.model,
    }


@router.post("/website-audit")
async def ai_website_audit(
    payload: AuditRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    url = _validate_public_http_url(payload.url)
    signals: dict = {"url": url, "fetched": False}
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "AIVORYX-SEO-Auditor/1.0"})
            html = resp.text[:200000]
            title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            desc_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', html, re.IGNORECASE)
            h1_count = len(re.findall(r"<h1\b", html, re.IGNORECASE))
            img_count = len(re.findall(r"<img\b", html, re.IGNORECASE))
            imgs_missing_alt = len(re.findall(r"<img(?![^>]*\balt=)[^>]*>", html, re.IGNORECASE))
            signals = {
                "url": str(resp.url),
                "fetched": True,
                "http_status": resp.status_code,
                "uses_https": str(resp.url).startswith("https://"),
                "response_time_ms": int(resp.elapsed.total_seconds() * 1000) if resp.elapsed else None,
                "has_title": bool(title_m),
                "title": title_m.group(1).strip()[:150] if title_m else None,
                "has_meta_description": bool(desc_m),
                "meta_description_length": len(desc_m.group(1).strip()) if desc_m else 0,
                "h1_count": h1_count,
                "has_viewport_meta": "name=\"viewport\"" in html.lower() or "name='viewport'" in html.lower(),
                "has_open_graph": "property=\"og:" in html.lower() or "property='og:" in html.lower(),
                "has_structured_data": "application/ld+json" in html.lower(),
                "image_count": img_count,
                "images_missing_alt": imgs_missing_alt,
                "html_size_kb": round(len(html.encode("utf-8")) / 1024, 1),
            }
    except Exception as exc:
        signals["fetch_error"] = str(exc)

    ai_result = None
    if signals.get("fetched"):
        prompt = f"Audit these real technical website signals and give prioritized recommendations:\n{signals}"
        ai_result = await generate_gemini_response(prompt, task_type="audit", language=payload.language)

    record = WebsiteAudit(
        user_id=user.id if user else None,
        url=url,
        technical_signals=signals,
        ai_summary=ai_result.text if (ai_result and ai_result.configured and not ai_result.error) else None,
        status="completed" if signals.get("fetched") else "fetch_failed",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "audit_id": record.id,
        "technical_signals": signals,
        "gemini_configured": bool(ai_result.configured) if ai_result else bool(get_settings().GEMINI_API_KEY),
        "ai_recommendations": ai_result.text if (ai_result and ai_result.text) else None,
        "ai_note": ai_result.error if (ai_result and ai_result.error) else None,
    }


@router.post("/content-generator")
async def ai_content_generator(payload: ContentGenRequest):
    prompt = (
        f"Content Type: {payload.content_type}\n"
        f"Topic: {payload.topic}\n"
        f"Target Audience: {payload.audience}\n"
        f"Tone: {payload.tone}\n"
        "Deliver ready-to-publish copy with a clear CTA. Avoid fabricated statistics."
    )
    result = await generate_gemini_response(prompt, task_type="content", language=payload.language)
    if not result.configured:
        return {"configured": False, "error": result.error, "required_env": ["GEMINI_API_KEY"]}
    if result.error:
        raise HTTPException(status_code=502, detail=result.error)
    return {"configured": True, "content": result.text, "model": result.model}


@router.post("/lead-scoring")
async def ai_lead_scoring(payload: LeadScoreAIRequest, db: Session = Depends(get_db)):
    if payload.lead_id:
        lead = db.get(Lead, payload.lead_id)
        if lead:
            score, breakdown = compute_deterministic_lead_score(
                email=lead.email,
                phone=lead.phone,
                company=lead.company,
                website=lead.website,
                budget_range=lead.budget_range,
                service_interest=lead.service_interest,
                marketing_consent=lead.marketing_consent,
            )
            lead.lead_score = score
            lead.score_breakdown = breakdown
            db.commit()
            base_notes = lead.notes
        else:
            raise HTTPException(status_code=404, detail="Lead not found.")
    else:
        score, breakdown = compute_deterministic_lead_score(
            email=payload.email,
            phone=payload.phone,
            company=payload.company,
            website=payload.website,
            budget_range=payload.budget_range,
            service_interest=payload.service_interest,
            marketing_consent=payload.marketing_consent,
        )
        base_notes = payload.notes

    tier = "Hot" if score >= 70 else ("Warm" if score >= 45 else "Cold")
    gemini_insight = None
    prompt = f"Deterministic Lead Score: {score}/100 ({tier}). Breakdown: {breakdown}. Notes: {base_notes}."
    ai_res = await generate_gemini_response(prompt, task_type="lead_score", language=payload.language)
    if ai_res.configured and ai_res.text:
        gemini_insight = ai_res.text
    return {
        "score": score,
        "tier": tier,
        "breakdown": breakdown,
        "scoring_method": "deterministic+gemini" if gemini_insight else "deterministic",
        "gemini_configured": ai_res.configured,
        "ai_insight": gemini_insight,
    }


@router.post("/roi-calculator")
def calculate_roi(
    payload: ROIRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Pure deterministic transparent ROI calculator using user-supplied inputs."""
    current_deals = payload.monthly_leads * (payload.current_conversion_rate / 100.0)
    current_revenue = current_deals * payload.avg_deal_value

    improved_conversion_rate = min(100.0, payload.current_conversion_rate * (1 + payload.projected_lift_percent / 100.0))
    projected_deals = payload.monthly_leads * (improved_conversion_rate / 100.0)
    projected_revenue = projected_deals * payload.avg_deal_value
    incremental_revenue = max(0.0, projected_revenue - current_revenue)

    monthly_hours_saved = payload.hours_saved_per_week * 4.33
    monthly_time_savings_value = monthly_hours_saved * payload.hourly_cost

    total_monthly_benefit = incremental_revenue + monthly_time_savings_value
    net_monthly_gain = total_monthly_benefit - payload.monthly_service_cost
    roi_percent = (
        round((net_monthly_gain / payload.monthly_service_cost) * 100.0, 1)
        if payload.monthly_service_cost > 0
        else None
    )
    payback_months = (
        round(payload.monthly_service_cost / total_monthly_benefit, 2)
        if total_monthly_benefit > 0 and payload.monthly_service_cost > 0
        else None
    )

    result = {
        "currency": payload.currency,
        "current_monthly_revenue": round(current_revenue, 2),
        "projected_monthly_revenue": round(projected_revenue, 2),
        "incremental_monthly_revenue": round(incremental_revenue, 2),
        "monthly_hours_saved": round(monthly_hours_saved, 1),
        "monthly_time_savings_value": round(monthly_time_savings_value, 2),
        "total_monthly_benefit": round(total_monthly_benefit, 2),
        "net_monthly_gain": round(net_monthly_gain, 2),
        "annual_net_gain": round(net_monthly_gain * 12, 2),
        "roi_percent": roi_percent,
        "payback_months": payback_months,
        "disclaimer": "Deterministic estimate calculated strictly from your input assumptions—not a guaranteed outcome.",
    }
    calc = ROICalculation(user_id=user.id if user else None, **payload.model_dump(), result=result)
    db.add(calc)
    db.commit()
    return result
