from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.project import Deliverable, DailyReport, EmployeeAvailability, Project, Task, TimeLog
from app.models.user import User
from app.services.storage_service import save_uploaded_file

router = APIRouter(prefix="/employee", tags=["Employee Panel"])
employee_or_admin = require_roles("employee", "super_admin")


class DailyReportPayload(BaseModel):
    report_date: date = Field(default_factory=date.today)
    summary: str = Field(min_length=5, max_length=3000)
    completed_tasks: str = ""
    blockers: Optional[str] = None
    next_plan: Optional[str] = None
    hours_logged: float = Field(default=0.0, ge=0.0, le=24.0)


class TimeLogPayload(BaseModel):
    project_id: Optional[int] = None
    task_id: Optional[int] = None
    work_date: date = Field(default_factory=date.today)
    hours: float = Field(gt=0.0, le=24.0)
    description: str = ""


class AvailabilitySlotItem(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    is_available: bool = True
    start_time: str = "09:00"
    end_time: str = "18:00"
    break_start: Optional[str] = "13:00"
    break_end: Optional[str] = "14:00"
    shift_label: str = "Standard"
    timezone: str = "Asia/Kolkata"
    slot_durations: list[int] = [15, 30, 60]


class TaskStatusPayload(BaseModel):
    status: str = Field(pattern="^(todo|in_progress|review|done)$")


@router.get("/overview")
def employee_overview(user: User = Depends(employee_or_admin), db: Session = Depends(get_db)):
    tasks = db.query(Task).filter(Task.assigned_to_id == user.id).order_by(Task.due_date.asc()).all()
    project_ids = list({t.project_id for t in tasks})
    projects = db.query(Project).filter((Project.manager_id == user.id) | (Project.id.in_(project_ids or [-1]))).all()
    reports = db.query(DailyReport).filter(DailyReport.employee_id == user.id).order_by(DailyReport.report_date.desc()).limit(30).all()
    time_logs = db.query(TimeLog).filter(TimeLog.employee_id == user.id).order_by(TimeLog.work_date.desc()).limit(50).all()
    availability = db.query(EmployeeAvailability).filter(EmployeeAvailability.employee_id == user.id).order_by(EmployeeAvailability.day_of_week.asc()).all()
    return {
        "tasks": [
            {
                "id": t.id,
                "project_id": t.project_id,
                "title": t.title,
                "description": t.description,
                "status": t.status,
                "priority": t.priority,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "estimated_hours": t.estimated_hours,
            }
            for t in tasks
        ],
        "projects": [
            {"id": p.id, "title": p.title, "status": p.status, "progress_percent": p.progress_percent}
            for p in projects
        ],
        "daily_reports": [
            {
                "id": r.id,
                "report_date": r.report_date.isoformat(),
                "summary": r.summary,
                "completed_tasks": r.completed_tasks,
                "blockers": r.blockers,
                "hours_logged": r.hours_logged,
            }
            for r in reports
        ],
        "time_logs": [
            {
                "id": tl.id,
                "work_date": tl.work_date.isoformat(),
                "hours": tl.hours,
                "description": tl.description,
                "project_id": tl.project_id,
            }
            for tl in time_logs
        ],
        "availability": [
            {
                "day_of_week": a.day_of_week,
                "is_available": a.is_available,
                "start_time": a.start_time,
                "end_time": a.end_time,
                "break_start": a.break_start,
                "break_end": a.break_end,
                "shift_label": a.shift_label,
                "timezone": a.timezone,
                "slot_durations": a.slot_durations,
            }
            for a in availability
        ],
        "total_hours_logged": round(sum(tl.hours for tl in time_logs), 2),
    }


@router.patch("/tasks/{task_id}")
def update_task_status(task_id: int, payload: TaskStatusPayload, user: User = Depends(employee_or_admin), db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t or (user.role != "super_admin" and t.assigned_to_id != user.id):
        raise HTTPException(status_code=404, detail="Task not found.")
    t.status = payload.status
    db.commit()
    return {"id": t.id, "status": t.status}


@router.post("/daily-reports", status_code=201)
def submit_daily_report(payload: DailyReportPayload, user: User = Depends(employee_or_admin), db: Session = Depends(get_db)):
    r = DailyReport(employee_id=user.id, **payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "report_date": r.report_date.isoformat(), "hours_logged": r.hours_logged}


@router.post("/time-logs", status_code=201)
def log_time(payload: TimeLogPayload, user: User = Depends(employee_or_admin), db: Session = Depends(get_db)):
    tl = TimeLog(employee_id=user.id, **payload.model_dump())
    db.add(tl)
    db.commit()
    db.refresh(tl)
    return {"id": tl.id, "hours": tl.hours, "work_date": tl.work_date.isoformat()}


@router.put("/availability")
def save_availability(slots: list[AvailabilitySlotItem], user: User = Depends(employee_or_admin), db: Session = Depends(get_db)):
    db.query(EmployeeAvailability).filter(EmployeeAvailability.employee_id == user.id).delete()
    for item in slots:
        db.add(EmployeeAvailability(employee_id=user.id, **item.model_dump()))
    db.commit()
    return {"saved": len(slots), "message": "Availability schedule updated."}


@router.post("/deliverables", status_code=201)
async def upload_deliverable(
    project_id: int = Form(...),
    title: str = Form(...),
    notes: Optional[str] = Form(default=None),
    file: UploadFile = File(...),
    user: User = Depends(employee_or_admin),
    db: Session = Depends(get_db),
):
    url, safe_name, provider, _size = await save_uploaded_file(file, folder="deliverables")
    d = Deliverable(
        project_id=project_id,
        uploaded_by_id=user.id,
        title=title,
        file_name=safe_name,
        file_url=url,
        storage_provider=provider,
        notes=notes,
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return {"id": d.id, "title": d.title, "file_url": d.file_url, "storage_provider": provider}
