from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    host_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    client_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    lead_id: Mapped[int | None] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"), nullable=True)
    attendee_name: Mapped[str] = mapped_column(String(150), nullable=False)
    attendee_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    attendee_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    company: Mapped[str | None] = mapped_column(String(180), nullable=True)
    service_topic: Mapped[str] = mapped_column(String(180), default="Discovery Call")
    notes: Mapped[str] = mapped_column(Text, default="")
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30)  # 15 | 30 | 60
    start_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    end_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    attendee_timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    status: Mapped[str] = mapped_column(String(32), default="confirmed", index=True)  # confirmed | rescheduled | cancelled | completed
    google_event_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    google_meet_link: Mapped[str | None] = mapped_column(String(400), nullable=True)
    calendar_sync_status: Mapped[str] = mapped_column(String(40), default="unconfigured")  # synced | unconfigured | error
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
