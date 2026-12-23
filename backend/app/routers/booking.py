from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

import pytz
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user, require_roles
from app.models.booking import Appointment
from app.models.crm import Lead
from app.models.project import EmployeeAvailability, Holiday
from app.models.user import User
from app.services.email_service import get_calendar_sync_info
from app.services.n8n_service import trigger_workflow

router = APIRouter(prefix="/booking", tags=["Flexible Scheduling & Meetings"])


class BookMeetingPayload(BaseModel):
    attendee_name: str = Field(min_length=2, max_length=150)
    attendee_email: EmailStr
    attendee_phone: Optional[str] = None
    company: Optional[str] = None
    service_topic: str = "AI Strategy & Discovery Call"
    notes: str = ""
    duration_minutes: int = Field(default=30)
    start_time_utc: datetime
    attendee_timezone: str = "Asia/Kolkata"
    host_id: Optional[int] = None


class ReschedulePayload(BaseModel):
    new_start_time_utc: datetime
    duration_minutes: Optional[int] = None


def _parse_hhmm(s: str) -> time:
    hh, mm = s.split(":")
    return time(int(hh), int(mm))


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _has_conflict(db: Session, start_utc: datetime, end_utc: datetime, exclude_id: Optional[int] = None, host_id: Optional[int] = None) -> bool:
    q = db.query(Appointment).filter(
        Appointment.status.in_(["confirmed", "rescheduled"]),
        Appointment.start_time_utc < end_utc,
        Appointment.end_time_utc > start_utc,
    )
    if host_id:
        q = q.filter((Appointment.host_id == host_id) | (Appointment.host_id == None))
    if exclude_id:
        q = q.filter(Appointment.id != exclude_id)
    return q.first() is not None


@router.get("/info")
def booking_info():
    return {
        "durations": [15, 30, 60],
        "popular_timezones": [
            "Asia/Kolkata", "UTC", "America/New_York", "America/Los_Angeles",
            "Europe/London", "Europe/Berlin", "Asia/Dubai", "Asia/Singapore", "Australia/Sydney",
        ],
        "google_calendar": get_calendar_sync_info(),
    }


@router.get("/slots")
def get_available_slots(
    target_date: date = Query(..., description="Date in attendee timezone (YYYY-MM-DD)"),
    duration: int = Query(30, description="15, 30, or 60 minutes"),
    tz: str = Query("Asia/Kolkata"),
    host_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    if duration not in (15, 30, 60):
        raise HTTPException(status_code=400, detail="Duration must be 15, 30, or 60 minutes.")
    try:
        user_tz = pytz.timezone(tz)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid timezone identifier.")

    # Holiday check
    if db.query(Holiday).filter(Holiday.holiday_date == target_date).first():
        return {"date": target_date.isoformat(), "timezone": tz, "is_holiday": True, "slots": []}

    day_of_week = target_date.weekday()
    avail_q = db.query(EmployeeAvailability).filter(
        EmployeeAvailability.day_of_week == day_of_week,
        EmployeeAvailability.is_available == True,
    )
    if host_id:
        avail_q = avail_q.filter(EmployeeAvailability.employee_id == host_id)
    avail = avail_q.first()

    # Fallback studio schedule (Mon–Sat 09:00–20:00 IST with 13:00–14:00 break) if no employee custom rows yet
    if avail:
        studio_tz = pytz.timezone(avail.timezone or "Asia/Kolkata")
        start_t = _parse_hhmm(avail.start_time)
        end_t = _parse_hhmm(avail.end_time)
        b_start = _parse_hhmm(avail.break_start) if avail.break_start else None
        b_end = _parse_hhmm(avail.break_end) if avail.break_end else None
    else:
        studio_tz = pytz.timezone("Asia/Kolkata")
        if day_of_week == 6:  # Sunday closed by default unless staff enables weekend shift
            return {"date": target_date.isoformat(), "timezone": tz, "slots": [], "note": "No staff scheduled on Sunday."}
        start_t, end_t = time(9, 0), time(20, 0)
        b_start, b_end = time(13, 0), time(14, 0)

    local_start = studio_tz.localize(datetime.combine(target_date, start_t))
    local_end = studio_tz.localize(datetime.combine(target_date, end_t))
    break_start_dt = studio_tz.localize(datetime.combine(target_date, b_start)) if b_start else None
    break_end_dt = studio_tz.localize(datetime.combine(target_date, b_end)) if b_end else None

    slots = []
    now_utc = datetime.now(timezone.utc)
    cursor = local_start
    delta = timedelta(minutes=duration)
    while cursor + delta <= local_end:
        slot_end = cursor + delta
        in_break = (
            break_start_dt and break_end_dt and cursor < break_end_dt and slot_end > break_start_dt
        )
        utc_start = cursor.astimezone(timezone.utc)
        utc_end = slot_end.astimezone(timezone.utc)
        if not in_break and utc_start > now_utc + timedelta(minutes=15):
            if not _has_conflict(db, utc_start, utc_end, host_id=host_id):
                display_start = utc_start.astimezone(user_tz)
                slots.append(
                    {
                        "start_time_utc": utc_start.isoformat(),
                        "end_time_utc": utc_end.isoformat(),
                        "display_time": display_start.strftime("%H:%M"),
                        "display_label": display_start.strftime("%I:%M %p %Z"),
                    }
                )
        cursor += timedelta(minutes=30 if duration >= 30 else 15)

    return {
        "date": target_date.isoformat(),
        "timezone": tz,
        "duration_minutes": duration,
        "slots": slots,
        "google_calendar_configured": get_calendar_sync_info()["configured"],
    }


@router.post("/appointments", status_code=status.HTTP_201_CREATED)
async def book_appointment(
    payload: BookMeetingPayload,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if payload.duration_minutes not in (15, 30, 60):
        raise HTTPException(status_code=400, detail="Duration must be 15, 30, or 60 minutes.")

    start_utc = _ensure_utc(payload.start_time_utc)
    end_utc = start_utc + timedelta(minutes=payload.duration_minutes)

    if start_utc <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Cannot book a meeting in the past.")

    # Strict double-booking prevention
    if _has_conflict(db, start_utc, end_utc, host_id=payload.host_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That time slot is already booked. Please choose another slot.",
        )

    # Create or link CRM lead
    lead = db.query(Lead).filter(Lead.email == payload.attendee_email.lower().strip()).first()
    if lead and lead.stage in ("new_lead", "contacted", "qualified"):
        lead.stage = "meeting_booked"

    cal_info = get_calendar_sync_info()
    appt = Appointment(
        host_id=payload.host_id,
        client_id=user.id if user else None,
        lead_id=lead.id if lead else None,
        attendee_name=payload.attendee_name.strip(),
        attendee_email=payload.attendee_email.lower().strip(),
        attendee_phone=payload.attendee_phone,
        company=payload.company,
        service_topic=payload.service_topic,
        notes=payload.notes,
        duration_minutes=payload.duration_minutes,
        start_time_utc=start_utc,
        end_time_utc=end_utc,
        attendee_timezone=payload.attendee_timezone,
        status="confirmed",
        calendar_sync_status="synced" if cal_info["configured"] else "unconfigured",
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)

    await trigger_workflow(
        db,
        trigger_event="appointment.booked",
        payload={
            "appointment_id": appt.id,
            "attendee_name": appt.attendee_name,
            "attendee_email": appt.attendee_email,
            "service_topic": appt.service_topic,
            "start_time_utc": appt.start_time_utc.isoformat(),
            "duration_minutes": appt.duration_minutes,
        },
        recipient_email=appt.attendee_email,
    )

    return {
        "id": appt.id,
        "status": appt.status,
        "start_time_utc": appt.start_time_utc.isoformat(),
        "end_time_utc": appt.end_time_utc.isoformat(),
        "duration_minutes": appt.duration_minutes,
        "calendar_sync_status": appt.calendar_sync_status,
        "google_meet_link": appt.google_meet_link,
        "note": (
            "Meeting booked and synced."
            if cal_info["configured"]
            else "Meeting reserved in AIVORYX database. Google Calendar & Meet links require GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET."
        ),
    }


@router.get("/appointments")
def list_appointments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Appointment)
    if user.role == "client":
        q = q.filter((Appointment.client_id == user.id) | (Appointment.attendee_email == user.email))
    elif user.role == "employee":
        q = q.filter((Appointment.host_id == user.id) | (Appointment.host_id == None))
    rows = q.order_by(Appointment.start_time_utc.desc()).all()
    return [
        {
            "id": a.id,
            "attendee_name": a.attendee_name,
            "attendee_email": a.attendee_email,
            "service_topic": a.service_topic,
            "duration_minutes": a.duration_minutes,
            "start_time_utc": a.start_time_utc.isoformat(),
            "attendee_timezone": a.attendee_timezone,
            "status": a.status,
            "calendar_sync_status": a.calendar_sync_status,
            "google_meet_link": a.google_meet_link,
        }
        for a in rows
    ]


@router.patch("/appointments/{appointment_id}/reschedule")
def reschedule_appointment(
    appointment_id: int,
    payload: ReschedulePayload,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    appt = db.get(Appointment, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if user.role == "client" and appt.client_id != user.id and appt.attendee_email != user.email:
        raise HTTPException(status_code=403, detail="Not authorized.")
    duration = payload.duration_minutes or appt.duration_minutes
    new_start = _ensure_utc(payload.new_start_time_utc)
    new_end = new_start + timedelta(minutes=duration)
    if _has_conflict(db, new_start, new_end, exclude_id=appt.id, host_id=appt.host_id):
        raise HTTPException(status_code=409, detail="Target slot is already booked.")
    appt.start_time_utc = new_start
    appt.end_time_utc = new_end
    appt.duration_minutes = duration
    appt.status = "rescheduled"
    db.commit()
    return {"id": appt.id, "status": appt.status, "start_time_utc": appt.start_time_utc.isoformat()}


@router.post("/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    appt = db.get(Appointment, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if user.role == "client" and appt.client_id != user.id and appt.attendee_email != user.email:
        raise HTTPException(status_code=403, detail="Not authorized.")
    appt.status = "cancelled"
    db.commit()
    return {"id": appt.id, "status": appt.status}
