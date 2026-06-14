"""预约管理。"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import Appointment, Doctor, Patient, User
from app.schemas.business import AppointmentIn, AppointmentOut, AppointmentUpdate

router = APIRouter(prefix="/appointments", tags=["预约"])

# 业务规则
MAX_PER_DOCTOR_PER_DAY = 5   # 每位医生每天最多接诊数
MIN_ADVANCE_DAYS = 3         # 需提前预约的天数


@router.get("", response_model=list[AppointmentOut])
def list_appointments(
    doctor_id: int | None = Query(None),
    patient_id: int | None = Query(None),
    department_id: int | None = Query(None),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    q = db.query(Appointment)
    # 病人只能看自己的预约
    if current.role == "patient":
        p = db.query(Patient).filter(Patient.user_id == current.id).first()
        q = q.filter(Appointment.patient_id == (p.id if p else -1))
    elif current.role == "doctor" and doctor_id is None:
        doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
        if doc:
            q = q.filter(Appointment.doctor_id == doc.id)
    if doctor_id is not None:
        q = q.filter(Appointment.doctor_id == doctor_id)
    if patient_id is not None:
        q = q.filter(Appointment.patient_id == patient_id)
    if department_id is not None:
        q = q.filter(Appointment.department_id == department_id)
    if status:
        q = q.filter(Appointment.status == status)
    return q.order_by(Appointment.appoint_time.desc()).all()


@router.post("", response_model=AppointmentOut)
def create_appointment(
    payload: AppointmentIn,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    patient = db.get(Patient, payload.patient_id)
    doctor = db.get(Doctor, payload.doctor_id)
    if not patient or not doctor:
        raise HTTPException(status_code=400, detail="病人或医生不存在")

    is_urgent = bool(payload.is_urgent)

    # 普通预约需校验：①提前至少3天 ②该医生当天未约满5人。紧急预约不受限制。
    if not is_urgent:
        if not payload.appoint_time:
            raise HTTPException(status_code=400, detail="请选择预约时间")
        appoint_date = payload.appoint_time.date()
        earliest = datetime.now().date() + timedelta(days=MIN_ADVANCE_DAYS)
        if appoint_date < earliest:
            raise HTTPException(
                status_code=400,
                detail=f"普通预约需至少提前{MIN_ADVANCE_DAYS}天，最早可约 {earliest}；"
                       f"如需尽快就诊请选择紧急预约。",
            )
        # 统计该医生当天的普通预约数（紧急、已取消不计入上限）
        booked = (
            db.query(Appointment)
            .filter(
                Appointment.doctor_id == doctor.id,
                Appointment.is_urgent == 0,
                Appointment.status != "canceled",
                func.date(Appointment.appoint_time) == appoint_date,
            )
            .count()
        )
        if booked >= MAX_PER_DOCTOR_PER_DAY:
            raise HTTPException(
                status_code=400,
                detail=f"{doctor.name}医生 {appoint_date} 的号已约满"
                       f"（每天限{MAX_PER_DOCTOR_PER_DAY}位），请改约其他日期或医生。",
            )

    appt = Appointment(
        **payload.model_dump(),
        patient_name=patient.name,
        status="pending",
    )
    if appt.department_id is None:
        appt.department_id = doctor.department_id
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt


@router.put("/{appt_id}", response_model=AppointmentOut)
def update_appointment(
    appt_id: int,
    payload: AppointmentUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    appt = db.get(Appointment, appt_id)
    if not appt:
        raise HTTPException(status_code=404, detail="预约不存在")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(appt, k, v)
    db.commit()
    db.refresh(appt)
    return appt


@router.delete("/{appt_id}")
def delete_appointment(
    appt_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    appt = db.get(Appointment, appt_id)
    if not appt:
        raise HTTPException(status_code=404, detail="预约不存在")
    db.delete(appt)
    db.commit()
    return {"ok": True}
