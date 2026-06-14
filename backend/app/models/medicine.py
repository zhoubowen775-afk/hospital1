"""医药物品表（药品/耗材库存管理）。"""
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Medicine(Base):
    __tablename__ = "medicine"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), index=True)           # 名称
    # 类别：drug 药品 / consumable 耗材 / device 器械
    category: Mapped[str] = mapped_column(String(16), default="drug", index=True)
    spec: Mapped[str] = mapped_column(String(128), default="")           # 规格
    unit: Mapped[str] = mapped_column(String(16), default="")            # 单位（盒/瓶/支）
    manufacturer: Mapped[str] = mapped_column(String(128), default="")   # 生产厂家
    price: Mapped[float] = mapped_column(Float, default=0.0)             # 单价
    stock: Mapped[int] = mapped_column(Integer, default=0)               # 当前库存
    warn_threshold: Mapped[int] = mapped_column(Integer, default=10)     # 库存预警线
    note: Mapped[str] = mapped_column(Text, default="")                  # 备注
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class StockLog(Base):
    """出入库流水。"""
    __tablename__ = "stock_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    medicine_id: Mapped[int] = mapped_column(Integer, index=True)
    medicine_name: Mapped[str] = mapped_column(String(128), default="")
    # 类型：in 入库 / out 出库
    change_type: Mapped[str] = mapped_column(String(8), default="in")
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    stock_after: Mapped[int] = mapped_column(Integer, default=0)         # 操作后库存
    operator_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
