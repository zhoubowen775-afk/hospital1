"""缴费账单与医保 schema。"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# ---------- 缴费账单 ----------
class BillCreate(BaseModel):
    patient_id: int
    item: str
    total_amount: float
    appointment_id: Optional[int] = None
    record_id: Optional[int] = None


class BillOut(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    item: str
    total_amount: float
    insurance_type: str
    reimburse_ratio: float
    insurance_covered: float
    self_paid: float
    status: str
    source: str
    created_at: datetime
    paid_at: Optional[datetime]

    class Config:
        from_attributes = True


# ---------- 医保（管理员可改）----------
class InsuranceUpsert(BaseModel):
    insurance_type: str = "城乡居民医保"
    reimburse_ratio: float = 0.7          # 0~1
    total_amount: Optional[float] = None
    reimbursed_amount: Optional[float] = None


class InsuranceOut(BaseModel):
    id: int
    patient_id: int
    insurance_type: str
    reimburse_ratio: float
    total_amount: float
    reimbursed_amount: float
    records: str

    class Config:
        from_attributes = True
