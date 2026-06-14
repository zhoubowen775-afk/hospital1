"""管理员管理用户登录凭证：重置医生/病人的用户名和密码。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.core.security import hash_password
from app.models import Doctor, Patient, User
from app.schemas.auth import CredentialUpdate, UserOut

router = APIRouter(prefix="/admin/credentials", tags=["管理员-账号管理"])


def _reset(db: Session, user: User, payload: CredentialUpdate) -> User:
    if not user:
        raise HTTPException(status_code=404, detail="账号不存在")
    if user.role == "admin":
        raise HTTPException(status_code=403, detail="不能在此修改管理员账号")
    # 改用户名（需查重）
    if payload.username and payload.username != user.username:
        exists = db.query(User).filter(
            User.username == payload.username, User.id != user.id
        ).first()
        if exists:
            raise HTTPException(status_code=400, detail="该用户名已被占用")
        user.username = payload.username
    # 改密码
    if payload.password:
        if len(payload.password) < 6:
            raise HTTPException(status_code=400, detail="密码至少6位")
        user.password_hash = hash_password(payload.password)
    db.commit()
    db.refresh(user)
    return user


@router.put("/doctor/{doctor_id}", response_model=UserOut)
def reset_doctor_credential(
    doctor_id: int,
    payload: CredentialUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """根据医生ID重置其登录账号/密码。"""
    doc = db.get(Doctor, doctor_id)
    if not doc:
        raise HTTPException(status_code=404, detail="医生不存在")
    user = db.get(User, doc.user_id)
    return _reset(db, user, payload)


@router.put("/patient/{patient_id}", response_model=UserOut)
def reset_patient_credential(
    patient_id: int,
    payload: CredentialUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """根据病人ID重置其登录账号/密码。"""
    p = db.get(Patient, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="病人不存在")
    user = db.get(User, p.user_id)
    return _reset(db, user, payload)
