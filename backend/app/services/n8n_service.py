import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.automation import AutomationExecution, AutomationWorkflow, ConsentPreference


def check_recipient_consent(db: Session, email: Optional[str], channel: str) -> bool:
    """Enforce customer consent and unsubscribe preferences before outbound marketing."""
    if not email:
        return True
    pref = db.query(ConsentPreference).filter(ConsentPreference.email == email.lower().strip()).first()
    if not pref:
        # Transactional channels allowed; bulk marketing requires explicit opt-in
        return channel not in ("email_marketing", "whatsapp_marketing")
    if pref.unsubscribed_all:
        return False
    if channel in ("email", "email_marketing"):
        return pref.email_marketing_opt_in
    if channel in ("whatsapp", "whatsapp_marketing"):
        return pref.whatsapp_opt_in
    if channel == "feedback":
        return pref.feedback_opt_in
    return True


async def trigger_workflow(
    db: Session,
    trigger_event: str,
    payload: dict,
    recipient_email: Optional[str] = None,
    bypass_approval: bool = False,
) -> list[AutomationExecution]:
    """Dispatch authenticated HMAC-signed webhooks to n8n workflows matching trigger_event."""
    settings = get_settings()
    workflows = (
        db.query(AutomationWorkflow)
        .filter(AutomationWorkflow.trigger_event == trigger_event, AutomationWorkflow.is_enabled == True)
        .all()
    )
    executions: list[AutomationExecution] = []
    for wf in workflows:
        execution = AutomationExecution(
            workflow_id=wf.id,
            payload=payload,
            status="queued",
        )
        # Consent guard
        if wf.respects_consent and wf.channel in ("email", "whatsapp", "email_marketing", "whatsapp_marketing"):
            email = recipient_email or payload.get("email")
            if email and not check_recipient_consent(db, email, wf.channel):
                execution.status = "skipped_no_consent"
                execution.error_message = f"Skipped: recipient '{email}' has not opted in or unsubscribed from {wf.channel}."
                execution.completed_at = datetime.now(timezone.utc)
                db.add(execution)
                db.commit()
                db.refresh(execution)
                executions.append(execution)
                continue

        # Human approval queue guard
        if wf.requires_approval and not bypass_approval:
            execution.status = "pending_approval"
            db.add(execution)
            db.commit()
            db.refresh(execution)
            executions.append(execution)
            continue

        db.add(execution)
        db.commit()
        db.refresh(execution)

        execution = await _send_execution(db, wf, execution, settings)
        executions.append(execution)
    return executions


async def _send_execution(
    db: Session,
    wf: AutomationWorkflow,
    execution: AutomationExecution,
    settings,
) -> AutomationExecution:
    if not settings.N8N_BASE_URL or not settings.N8N_WEBHOOK_SECRET:
        execution.status = "unconfigured"
        execution.error_message = (
            "n8n webhook integration is not configured. Set N8N_BASE_URL and N8N_WEBHOOK_SECRET in .env."
        )
        execution.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(execution)
        return execution

    url = f"{settings.N8N_BASE_URL.rstrip('/')}/webhook/{wf.webhook_path.lstrip('/')}"
    body_bytes = json.dumps(
        {
            "event": wf.trigger_event,
            "workflow": wf.slug,
            "execution_id": execution.id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": execution.payload,
        },
        default=str,
    ).encode("utf-8")

    signature = hmac.new(
        settings.N8N_WEBHOOK_SECRET.encode("utf-8"), body_bytes, hashlib.sha256
    ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-AIVORYX-Signature": f"sha256={signature}",
        "X-AIVORYX-Event": wf.trigger_event,
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, content=body_bytes, headers=headers)
            execution.response_body = resp.text[:1000]
            if 200 <= resp.status_code < 300:
                execution.status = "success"
                execution.error_message = None
            else:
                execution.status = "failed"
                execution.error_message = f"n8n returned HTTP {resp.status_code}"
    except httpx.HTTPError as exc:
        execution.status = "failed"
        execution.error_message = str(exc)

    wf.last_triggered_at = datetime.now(timezone.utc)
    execution.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execution)
    return execution


async def retry_execution(db: Session, execution: AutomationExecution) -> AutomationExecution:
    wf = db.get(AutomationWorkflow, execution.workflow_id)
    execution.retry_count += 1
    execution.status = "queued"
    db.commit()
    return await _send_execution(db, wf, execution, get_settings())
