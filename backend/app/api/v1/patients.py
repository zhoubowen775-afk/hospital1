"""病人管理。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.core.security import hash_password
from app.models import Patient, User
from app.schemas.business import PatientIn, PatientOut, PatientUpdate

router = APIRouter(prefix="/patients", tags=["病人"])


@router.get("", response_model=list[PatientOut])
def list_patients(
    keyword: str | None = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin", "doctor")),
):
    q = db.query(Patient)
    if keyword:
        q = q.filter(Patient.name.like(f"%{keyword}%"))
    return q.order_by(Patient.id).all()


@router.get("/me/profile", response_model=PatientOut)
def my_profile(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    p = db.query(Patient).filter(Patient.user_id == current.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="未找到病人档案")
    return p


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    p = db.get(Patient, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="病人不存在")
    return p


@router.post("", response_model=PatientOut)
def create_patient(
    payload: PatientIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    data = payload.model_dump()
    username = data.pop("username", None) or f"pat_{data['name']}"
    password = data.pop("password", None) or "123456"
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail=f"账号 {username} 已存在")
    user = User(
        username=username, password_hash=hash_password(password),
        role="patient", real_name=data["name"], phone=data.get("phone", ""),
    )
    db.add(user)
    db.flush()
    p = Patient(user_id=user.id, **data)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: int,
    payload: PatientUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin", "doctor")),
):
    p = db.get(Patient, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="病人不存在")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.delete("/{patient_id}")
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    p = db.get(Patient, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="病人不存在")
    db.delete(p)
    db.commit()
    return {"ok": True}
