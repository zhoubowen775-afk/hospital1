"""API v1 路由聚合。"""
from fastapi import APIRouter

from app.api.v1 import (
    admin, ai, appointments, auth, billing, credentials, doctors, knowledge,
    medical_records, medicines, misc, patients, prescriptions, stats,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(doctors.router)
api_router.include_router(patients.router)
api_router.include_router(appointments.router)
api_router.include_router(medical_records.router)
api_router.include_router(knowledge.router)
api_router.include_router(ai.router)
api_router.include_router(stats.router)
api_router.include_router(misc.router)
api_router.include_router(admin.router)
api_router.include_router(billing.router)
api_router.include_router(medicines.router)
api_router.include_router(prescriptions.router)
api_router.include_router(credentials.router)
