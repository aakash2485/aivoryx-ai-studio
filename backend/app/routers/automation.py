from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import require_roles, verify_hmac_signature
from app.models.automation import AutomationExecution, AutomationWorkflow, ConsentPreference
from app.models.user import User
from app.services.n8n_service import retry_execution, trigger_workflow

router = APIRouter(prefix="/automation", tags=["Marketing Automation (n8n)"])
admin_only = require_roles("super_admin")


class WorkflowUpdatePayload(BaseModel):
    is_enabled: Optional[bool] = None
    requires_approval: Optional[bool] = None
    respects_consent: Optional[bool] = None
    webhook_path: Optional[str] = None


class ManualTriggerPayload(BaseModel):
    payload: dict = {}
    recipient_email: Optional[str] = None


@router.get("/center")
def get_automation_center(user: User = Depends(admin_only), db: Session = Depends(get_db)):
    workflows = db.query(AutomationWorkflow).order_by(AutomationWorkflow.id.asc()).all()
    executions = db.query(AutomationExecution).order_by(AutomationExecution.triggered_at.desc()).limit(100).all()
    consents = db.query(ConsentPreference).order_by(ConsentPreference.updated_at.desc()).limit(100).all()
    settings = get_settings()
    return {
        "n8n_status": {
            "configured": bool(settings.N8N_BASE_URL and settings.N8N_WEBHOOK_SECRET),
            "base_url_set": bool(settings.N8N_BASE_URL),
            "webhook_secret_set": bool(settings.N8N_WEBHOOK_SECRET),
            "required_env": ["N8N_BASE_URL", "N8N_WEBHOOK_SECRET"],
        },
        "workflows": [
            {
                "id": w.id,
                "slug": w.slug,
                "name": w.name,
                "description": w.description,
                "trigger_event": w.trigger_event,
                "webhook_path": w.webhook_path,
                "channel": w.channel,
                "is_enabled": w.is_enabled,
                "requires_approval": w.requires_approval,
                "respects_consent": w.respects_consent,
                "n8n_template_file": w.n8n_template_file,
                "last_triggered_at": w.last_triggered_at.isoformat() if w.last_triggered_at else None,
            }
            for w in workflows
        ],
        "executions": [
            {
                "id": e.id,
                "workflow_id": e.workflow_id,
                "status": e.status,
                "payload": e.payload,
                "response_body": e.response_body,
                "error_message": e.error_message,
                "retry_count": e.retry_count,
                "triggered_at": e.triggered_at.isoformat(),
                "completed_at": e.completed_at.isoformat() if e.completed_at else None,
            }
            for e in executions
        ],
        "consent_ledger": [
            {
                "email": c.email,
                "email_marketing_opt_in": c.email_marketing_opt_in,
                "whatsapp_opt_in": c.whatsapp_opt_in,
                "feedback_opt_in": c.feedback_opt_in,
                "unsubscribed_all": c.unsubscribed_all,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in consents
        ],
    }


@router.patch("/workflows/{workflow_id}")
def update_workflow(workflow_id: int, payload: WorkflowUpdatePayload, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    w = db.get(AutomationWorkflow, workflow_id)
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(w, k, v)
    db.commit()
    return {"id": w.id, "is_enabled": w.is_enabled, "requires_approval": w.requires_approval}


@router.post("/workflows/{workflow_id}/trigger")
async def manual_trigger_workflow(
    workflow_id: int,
    payload: ManualTriggerPayload,
    user: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    w = db.get(AutomationWorkflow, workflow_id)
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    execs = await trigger_workflow(
        db,
        trigger_event=w.trigger_event,
        payload=payload.payload or {"manual_trigger_by": user.email},
        recipient_email=payload.recipient_email,
    )
    return {
        "triggered": len(execs),
        "executions": [{"id": e.id, "status": e.status, "error": e.error_message} for e in execs],
    }


@router.post("/executions/{execution_id}/retry")
async def retry_workflow_execution(execution_id: int, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    ex = db.get(AutomationExecution, execution_id)
    if not ex:
        raise HTTPException(status_code=404, detail="Execution log not found.")
    updated = await retry_execution(db, ex)
    return {"id": updated.id, "status": updated.status, "retry_count": updated.retry_count, "error": updated.error_message}


@router.post("/executions/{execution_id}/approve")
async def approve_workflow_execution(execution_id: int, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    ex = db.get(AutomationExecution, execution_id)
    if not ex:
        raise HTTPException(status_code=404, detail="Execution log not found.")
    if ex.status != "pending_approval":
        raise HTTPException(status_code=400, detail="Execution is not awaiting approval.")
    ex.approved_by_id = user.id
    db.commit()
    updated = await retry_execution(db, ex)
    return {"id": updated.id, "status": updated.status, "error": updated.error_message}


@router.post("/webhooks/n8n-callback")
async def n8n_inbound_webhook(request: Request, db: Session = Depends(get_db)):
    """Authenticated inbound webhook endpoint for n8n execution status callbacks."""
    settings = get_settings()
    if not settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="N8N_WEBHOOK_SECRET is not configured.")
    body = await request.body()
    signature = request.headers.get("X-AIVORYX-Signature", "")
    if not verify_hmac_signature(body, signature, settings.N8N_WEBHOOK_SECRET):
        raise HTTPException(status_code=401, detail="Invalid webhook HMAC signature.")
    data = await request.json()
    execution_id = data.get("execution_id")
    if execution_id:
        ex = db.get(AutomationExecution, int(execution_id))
        if ex:
            ex.status = data.get("status", "success")
            ex.response_body = str(data.get("message", ""))[:1000]
            ex.completed_at = datetime.now(timezone.utc)
            db.commit()
    return {"received": True}
