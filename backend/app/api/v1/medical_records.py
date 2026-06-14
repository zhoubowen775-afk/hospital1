"""病历与治疗记录管理。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import (
    Doctor, DoctorAdvice, MedicalRecord, Patient, TreatmentRecord, User,
)
from app.schemas.business import MedicalRecordIn, MedicalRecordOut

router = APIRouter(prefix="/medical-records", tags=["病历"])


def _current_doctor(db: Session, current: User) -> Doctor:
    doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
    if not doc:
        raise HTTPException(status_code=403, detail="当前账号不是医生")
    return doc


@router.get("", response_model=list[MedicalRecordOut])
def list_records(
    patient_id: int | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    q = db.query(MedicalRecord)
    if current.role == "patient":
        p = db.query(Patient).filter(Patient.user_id == current.id).first()
        q = q.filter(MedicalRecord.patient_id == (p.id if p else -1))
    elif patient_id is not None:
        q = q.filter(MedicalRecord.patient_id == patient_id)
    return q.order_by(MedicalRecord.created_at.desc()).all()


@router.get("/{record_id}")
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    rec = db.get(MedicalRecord, record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    treatment = db.query(TreatmentRecord).filter(
        TreatmentRecord.record_id == record_id
    ).first()
    advices = db.query(DoctorAdvice).filter(
        DoctorAdvice.record_id == record_id
    ).all()
    return {
        "record": MedicalRecordOut.model_validate(rec),
        "treatment": {
            "drug_plan": treatment.drug_plan if treatment else "",
            "surgery_plan": treatment.surgery_plan if treatment else "",
            "rehab_plan": treatment.rehab_plan if treatment else "",
        },
        "advices": [{"id": a.id, "content": a.content} for a in advices],
    }


@router.post("", response_model=MedicalRecordOut)
def create_record(
    payload: MedicalRecordIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("doctor", "admin")),
):
    doc = _current_doctor(db, current) if current.role == "doctor" else None
    rec = MedicalRecord(
        patient_id=payload.patient_id,
        doctor_id=doc.id if doc else 0,
        appointment_id=payload.appointment_id,
        condition=payload.condition,
        diagnosis=payload.diagnosis,
        recovery=payload.recovery,
    )
    db.add(rec)
    db.flush()
    db.add(TreatmentRecord(
        record_id=rec.id,
        drug_plan=payload.drug_plan,
        surgery_plan=payload.surgery_plan,
        rehab_plan=payload.rehab_plan,
    ))
    if payload.advice:
        db.add(DoctorAdvice(
            record_id=rec.id, doctor_id=doc.id if doc else 0,
            content=payload.advice,
        ))
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=MedicalRecordOut)
def update_record(
    record_id: int,
    payload: MedicalRecordIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("doctor", "admin")),
):
    rec = db.get(MedicalRecord, record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    rec.condition = payload.condition
    rec.diagnosis = payload.diagnosis
    rec.recovery = payload.recovery

    treatment = db.query(TreatmentRecord).filter(
        TreatmentRecord.record_id == record_id
    ).first()
    if not treatment:
        treatment = TreatmentRecord(record_id=record_id)
        db.add(treatment)
    treatment.drug_plan = payload.drug_plan
    treatment.surgery_plan = payload.surgery_plan
    treatment.rehab_plan = payload.rehab_plan
    db.commit()
    db.refresh(rec)
    return rec
