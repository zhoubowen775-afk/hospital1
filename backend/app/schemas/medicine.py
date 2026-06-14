"""医药物品 schema。"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MedicineIn(BaseModel):
    name: str
    category: str = "drug"
    spec: str = ""
    unit: str = ""
    manufacturer: str = ""
    price: float = 0.0
    stock: int = 0
    warn_threshold: int = 10
    note: str = ""


class MedicineUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    spec: Optional[str] = None
    unit: Optional[str] = None
    manufacturer: Optional[str] = None
    price: Optional[float] = None
    warn_threshold: Optional[int] = None
    note: Optional[str] = None


class MedicineOut(BaseModel):
    id: int
    name: str
    category: str
    spec: str
    unit: str
    manufacturer: str
    price: float
    stock: int
    warn_threshold: int
    note: str

    class Config:
        from_attributes = True


class StockChange(BaseModel):
    change_type: str  # in 入库 / out 出库
    quantity: int
    note: str = ""


class StockLogOut(BaseModel):
    id: int
    medicine_id: int
    medicine_name: str
    change_type: str
    quantity: int
    stock_after: int
    note: str
    created_at: datetime

    class Config:
        from_attributes = True
