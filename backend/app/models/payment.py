"""缴费账单表。与医保关联：开单时根据病人医保报销比例自动计算报销额与自付额。"""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Bill(Base):
    __tablename__ = "bill"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"), index=True)
    patient_name: Mapped[str] = mapped_column(String(64), default="")
    # 可选关联来源
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointment.id"), nullable=True
    )
    record_id: Mapped[int | None] = mapped_column(
        ForeignKey("medical_record.id"), nullable=True
    )
    item: Mapped[str] = mapped_column(String(255), default="")          # 缴费项目
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)      # 总费用
    # 开单时的医保快照（即使日后医保政策变动，账单金额不变）
    insurance_type: Mapped[str] = mapped_column(String(64), default="")
    reimburse_ratio: Mapped[float] = mapped_column(Float, default=0.0)   # 报销比例
    insurance_covered: Mapped[float] = mapped_column(Float, default=0.0) # 医保报销额
    self_paid: Mapped[float] = mapped_column(Float, default=0.0)         # 个人自付额
    # 状态：unpaid 待缴费 / paid 已缴费
    status: Mapped[str] = mapped_column(String(16), default="unpaid", index=True)
    source: Mapped[str] = mapped_column(String(16), default="manual")    # manual/auto
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("user.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
