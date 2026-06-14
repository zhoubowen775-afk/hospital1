"""统计：医生首页、管理员看板。"""
from datetime import datetime, time

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import (
    Appointment, Department, Doctor, KnowledgeDocument, Patient, User,
)

router = APIRouter(prefix="/stats", tags=["统计"])


def _today_range():
    today = datetime.now().date()
    return datetime.combine(today, time.min), datetime.combine(today, time.max)


@router.get("/doctor")
def doctor_stats(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """医生首页统计：今日预约、待诊、历史诊疗、科室分布。"""
    doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
    doc_id = doc.id if doc else -1
    start, end = _today_range()

    today_q = db.query(Appointment).filter(
        Appointment.doctor_id == doc_id,
        Appointment.appoint_time >= start,
        Appointment.appoint_time <= end,
    )
    today_count = today_q.count()
    pending_count = today_q.filter(Appointment.status == "pending").count()
    history_count = db.query(Appointment).filter(
        Appointment.doctor_id == doc_id, Appointment.status == "done"
    ).count()

    # 按科室统计该医生预约量（演示用整体科室分布）
    dept_rows = (
        db.query(Department.name, func.count(Appointment.id))
        .outerjoin(Appointment, Appointment.department_id == Department.id)
        .group_by(Department.name)
        .all()
    )
    return {
        "today_appointments": today_count,
        "today_pending": pending_count,
        "history_treated": history_count,
        "department_distribution": [
            {"name": name, "value": cnt} for name, cnt in dept_rows
        ],
    }


@router.get("/admin")
def admin_stats(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """管理员看板：总量 + 预约状态分布 + 科室分布。"""
    status_rows = (
        db.query(Appointment.status, func.count(Appointment.id))
        .group_by(Appointment.status).all()
    )
    dept_rows = (
        db.query(Department.name, func.count(Doctor.id))
        .outerjoin(Doctor, Doctor.department_id == Department.id)
        .group_by(Department.name).all()
    )
    return {
        "totals": {
            "doctors": db.query(Doctor).count(),
            "patients": db.query(Patient).count(),
            "appointments": db.query(Appointment).count(),
            "knowledge_docs": db.query(KnowledgeDocument).count(),
        },
        "appointment_status": [
            {"name": s or "未知", "value": c} for s, c in status_rows
        ],
        "doctor_by_department": [
            {"name": n, "value": c} for n, c in dept_rows
        ],
    }
