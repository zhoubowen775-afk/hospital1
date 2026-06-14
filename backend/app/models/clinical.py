"""临床业务表：预约、病历、治疗记录、医嘱、医保、病例库。"""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Appointment(Base):
    __tablename__ = "appointment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"), index=True)
    department_id: Mapped[int | None] = mapped_column(
        ForeignKey("department.id"), nullable=True
    )
    patient_name: Mapped[str] = mapped_column(String(64), default="")
    cause: Mapped[str] = mapped_column(Text, default="")            # 病因
    appoint_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    advice: Mapped[str] = mapped_column(Text, default="")           # 治疗建议
    # 预约状态：pending 待就诊 / visiting 就诊中 / done 已完成 / canceled 已取消
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    # 是否紧急预约：1 紧急（不受每日上限与提前天数限制）
    is_urgent: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class MedicalRecord(Base):
    __tablename__ = "medical_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"), index=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointment.id"), nullable=True
    )
    condition: Mapped[str] = mapped_column(Text, default="")        # 当前病情
    diagnosis: Mapped[str] = mapped_column(Text, default="")        # 诊断结果
    recovery: Mapped[str] = mapped_column(Text, default="")         # 恢复情况
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class TreatmentRecord(Base):
    __tablename__ = "treatment_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    record_id: Mapped[int] = mapped_column(ForeignKey("medical_record.id"), index=True)
    drug_plan: Mapped[str] = mapped_column(Text, default="")        # 药物治疗
    surgery_plan: Mapped[str] = mapped_column(Text, default="")     # 手术治疗
    rehab_plan: Mapped[str] = mapped_column(Text, default="")       # 康复方案
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DoctorAdvice(Base):
    __tablename__ = "doctor_advice"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    record_id: Mapped[int] = mapped_column(ForeignKey("medical_record.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"), index=True)
    content: Mapped[str] = mapped_column(Text, default="")          # 医嘱内容
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Insurance(Base):
    __tablename__ = "insurance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"), index=True)
    insurance_type: Mapped[str] = mapped_column(String(64), default="")   # 医保类型
    reimburse_ratio: Mapped[float] = mapped_column(Float, default=0.0)     # 报销比例
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)        # 累计费用
    reimbursed_amount: Mapped[float] = mapped_column(Float, default=0.0)   # 报销金额
    records: Mapped[str] = mapped_column(Text, default="")                 # 报销记录(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class CaseLibrary(Base):
    """病例库：用于相似病例检索。"""
    __tablename__ = "case_library"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    disease: Mapped[str] = mapped_column(String(128), default="", index=True)
    symptoms: Mapped[str] = mapped_column(Text, default="")         # 症状
    diagnosis: Mapped[str] = mapped_column(Text, default="")        # 诊断
    treatment: Mapped[str] = mapped_column(Text, default="")        # 治疗方案
    outcome: Mapped[str] = mapped_column(Text, default="")          # 治疗结果
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
