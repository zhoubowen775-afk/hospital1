"""处方 schema。"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class PrescriptionItemIn(BaseModel):
    medicine_id: int
    quantity: int
    usage: str = ""


class PrescriptionCreate(BaseModel):
    patient_id: int
    record_id: Optional[int] = None
    diagnosis: str = ""
    note: str = ""
    items: List[PrescriptionItemIn]
    generate_bill: bool = True  # 是否自动生成缴费账单


class PrescriptionItemOut(BaseModel):
    id: int
    medicine_id: int
    medicine_name: str
    spec: str
    unit: str
    price: float
    quantity: int
    subtotal: float
    usage: str

    class Config:
        from_attributes = True


class PrescriptionOut(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    doctor_id: int
    doctor_name: str
    record_id: Optional[int]
    diagnosis: str
    total_amount: float
    note: str
    bill_id: Optional[int]
    created_at: datetime
    items: List[PrescriptionItemOut] = []

    class Config:
        from_attributes = True


class MedicineOption(BaseModel):
    """开处方时可选药品（医生可见的精简信息）。"""
    id: int
    name: str
    spec: str
    unit: str
    price: float
    stock: int

    class Config:
        from_attributes = True
