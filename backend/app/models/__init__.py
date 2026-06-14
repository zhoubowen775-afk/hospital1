"""ORM 模型聚合导出。import 本模块即注册全部表到 Base.metadata。"""
from app.models.user import User
from app.models.people import Department, Doctor, Patient
from app.models.clinical import (
    Appointment,
    MedicalRecord,
    TreatmentRecord,
    DoctorAdvice,
    Insurance,
    CaseLibrary,
)
from app.models.knowledge import KnowledgeDocument, DocumentChunk, DoctorArticle
from app.models.logs import ChatHistory, LoginLog, OperationLog
from app.models.payment import Bill
from app.models.medicine import Medicine, StockLog
from app.models.prescription import Prescription, PrescriptionItem

__all__ = [
    "User",
    "Department",
    "Doctor",
    "Patient",
    "Appointment",
    "MedicalRecord",
    "TreatmentRecord",
    "DoctorAdvice",
    "Insurance",
    "CaseLibrary",
    "KnowledgeDocument",
    "DocumentChunk",
    "DoctorArticle",
    "ChatHistory",
    "LoginLog",
    "OperationLog",
    "Bill",
    "Medicine",
    "StockLog",
    "Prescription",
    "PrescriptionItem",
]
