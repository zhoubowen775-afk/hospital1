"""业务实体 schema：科室、医生、病人、预约、病历。"""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


# ---------- 科室 ----------
class DepartmentIn(BaseModel):
    name: str
    description: str = ""


class DepartmentOut(DepartmentIn):
    id: int

    class Config:
        from_attributes = True


# ---------- 医生 ----------
class DoctorIn(BaseModel):
    name: str
    department_id: Optional[int] = None
    gender: str = ""
    title: str = ""
    education: str = ""
    specialty: str = ""
    honor: str = ""
    intro: str = ""
    photo: str = ""
    is_featured: int = 0
    # 创建时可附带账号
    username: Optional[str] = None
    password: Optional[str] = None


class DoctorUpdate(BaseModel):
    name: Optional[str] = None
    department_id: Optional[int] = None
    gender: Optional[str] = None
    title: Optional[str] = None
    education: Optional[str] = None
    specialty: Optional[str] = None
    honor: Optional[str] = None
    intro: Optional[str] = None
    photo: Optional[str] = None
    is_featured: Optional[int] = None


class DoctorOut(BaseModel):
    id: int
    user_id: int
    department_id: Optional[int]
    name: str
    gender: str
    title: str
    education: str
    specialty: str
    honor: str
    intro: str
    photo: str
    is_featured: int

    class Config:
        from_attributes = True


# ---------- 病人 ----------
class PatientIn(BaseModel):
    name: str
    gender: str = ""
    birth_date: Optional[date] = None
    phone: str = ""
    id_card: str = ""
    address: str = ""
    allergy: str = ""
    username: Optional[str] = None
    password: Optional[str] = None


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    birth_date: Optional[date] = None
    phone: Optional[str] = None
    id_card: Optional[str] = None
    address: Optional[str] = None
    allergy: Optional[str] = None


class PatientOut(BaseModel):
    id: int
    user_id: int
    name: str
    gender: str
    birth_date: Optional[date]
    phone: str
    id_card: str
    address: str
    allergy: str

    class Config:
        from_attributes = True


# ---------- 预约 ----------
class AppointmentIn(BaseModel):
    patient_id: int
    doctor_id: int
    department_id: Optional[int] = None
    cause: str = ""
    appoint_time: Optional[datetime] = None
    is_urgent: int = 0  # 1=紧急预约，不受每日上限与提前天数限制


class AppointmentUpdate(BaseModel):
    cause: Optional[str] = None
    appoint_time: Optional[datetime] = None
    advice: Optional[str] = None
    status: Optional[str] = None


class AppointmentOut(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    department_id: Optional[int]
    patient_name: str
    cause: str
    appoint_time: Optional[datetime]
    advice: str
    status: str
    is_urgent: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- 病历 ----------
class MedicalRecordIn(BaseModel):
    patient_id: int
    appointment_id: Optional[int] = None
    condition: str = ""
    diagnosis: str = ""
    recovery: str = ""
    drug_plan: str = ""
    surgery_plan: str = ""
    rehab_plan: str = ""
    advice: str = ""


class MedicalRecordOut(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    appointment_id: Optional[int]
    condition: str
    diagnosis: str
    recovery: str
    created_at: datetime

    class Config:
        from_attributes = True
