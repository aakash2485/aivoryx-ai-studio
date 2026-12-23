import smtplib
from email.message import EmailMessage
from app.core.config import get_settings


def send_email(to_email: str, subject: str, html_body: str, text_body: str = "") -> dict:
    """Send transactional email via SMTP. Honestly reports unconfigured state when SMTP vars are missing."""
    settings = get_settings()
    if not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        return {
            "sent": False,
            "configured": False,
            "reason": "SMTP is not configured. Set SMTP_HOST, SMTP_USER, and SMTP_PASSWORD in .env.",
        }
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = to_email
    msg.set_content(text_body or subject)
    msg.add_alternative(html_body, subtype="html")
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return {"sent": True, "configured": True}
    except Exception as exc:
        return {"sent": False, "configured": True, "reason": str(exc)}


def get_calendar_sync_info() -> dict:
    """Return Google Calendar & Meet integration readiness."""
    settings = get_settings()
    configured = bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)
    return {
        "configured": configured,
        "calendar_id": settings.GOOGLE_CALENDAR_ID,
        "note": (
            "Google Calendar & Meet OAuth credentials configured."
            if configured
            else "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env to enable automatic Google Calendar sync & Meet link creation."
        ),
    }
