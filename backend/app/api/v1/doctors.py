"""科室、医生管理。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.core.security import hash_password
from app.models import Department, Doctor, User
from app.schemas.business import (
    DepartmentIn, DepartmentOut, DoctorIn, DoctorOut, DoctorUpdate,
)

router = APIRouter(tags=["科室与医生"])


# ---------- 科室 ----------
@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.id).all()


@router.post("/departments", response_model=DepartmentOut)
def create_department(
    payload: DepartmentIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    if db.query(Department).filter(Department.name == payload.name).first():
        raise HTTPException(status_code=400, detail="科室已存在")
    dept = Department(**payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


# ---------- 医生 ----------
@router.get("/doctors", response_model=list[DoctorOut])
def list_doctors(
    department_id: int | None = Query(None),
    featured: bool | None = Query(None),
    keyword: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Doctor)
    if department_id is not None:
        q = q.filter(Doctor.department_id == department_id)
    if featured:
        q = q.filter(Doctor.is_featured == 1)
    if keyword:
        q = q.filter(Doctor.name.like(f"%{keyword}%"))
    return q.order_by(Doctor.id).all()


@router.get("/doctors/{doctor_id}", response_model=DoctorOut)
def get_doctor(doctor_id: int, db: Session = Depends(get_db)):
    doc = db.get(Doctor, doctor_id)
    if not doc:
        raise HTTPException(status_code=404, detail="医生不存在")
    return doc


@router.post("/doctors", response_model=DoctorOut)
def create_doctor(
    payload: DoctorIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    data = payload.model_dump()
    username = data.pop("username", None)
    password = data.pop("password", None)

    # 为医生创建登录账号
    username = username or f"doc_{data['name']}"
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail=f"账号 {username} 已存在")
    user = User(
        username=username,
        password_hash=hash_password(password or "123456"),
        role="doctor",
        real_name=data["name"],
    )
    db.add(user)
    db.flush()

    doc = Doctor(user_id=user.id, **data)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.put("/doctors/{doctor_id}", response_model=DoctorOut)
def update_doctor(
    doctor_id: int,
    payload: DoctorUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    doc = db.get(Doctor, doctor_id)
    if not doc:
        raise HTTPException(status_code=404, detail="医生不存在")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(doc, k, v)
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/doctors/{doctor_id}")
def delete_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    doc = db.get(Doctor, doctor_id)
    if not doc:
        raise HTTPException(status_code=404, detail="医生不存在")
    db.delete(doc)
    db.commit()
    return {"ok": True}


@router.get("/doctors/me/profile", response_model=DoctorOut)
def my_doctor_profile(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """当前登录医生的档案。"""
    doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="未找到医生档案")
    return doc
