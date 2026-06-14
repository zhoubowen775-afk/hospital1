"""处方表 + 处方明细表。开处方时自动扣减药品库存。"""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Prescription(Base):
    __tablename__ = "prescription"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"), index=True)
    patient_name: Mapped[str] = mapped_column(String(64), default="")
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"), index=True)
    doctor_name: Mapped[str] = mapped_column(String(64), default="")
    record_id: Mapped[int | None] = mapped_column(
        ForeignKey("medical_record.id"), nullable=True
    )
    diagnosis: Mapped[str] = mapped_column(String(255), default="")
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)
    note: Mapped[str] = mapped_column(String(255), default="")
    bill_id: Mapped[int | None] = mapped_column(
        ForeignKey("bill.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class PrescriptionItem(Base):
    __tablename__ = "prescription_item"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prescription_id: Mapped[int] = mapped_column(
        ForeignKey("prescription.id"), index=True
    )
    medicine_id: Mapped[int] = mapped_column(Integer, index=True)
    medicine_name: Mapped[str] = mapped_column(String(128), default="")
    spec: Mapped[str] = mapped_column(String(128), default="")
    unit: Mapped[str] = mapped_column(String(16), default="")
    price: Mapped[float] = mapped_column(Float, default=0.0)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    subtotal: Mapped[float] = mapped_column(Float, default=0.0)
    usage: Mapped[str] = mapped_column(String(255), default="")    # 用法用量
