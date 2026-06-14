"""缴费系统 + 医保管理。

权限规则（按需求）：
- 缴费账单与医保信息：仅【病人本人】和【管理员】可查看，医生无权访问。
- 仅【管理员】可：开账单、改账单、删账单、新增/修改医保。
- 病人可：查看自己的账单与医保、对自己的待缴账单发起缴费。
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import Bill, Insurance, Patient, User
from app.schemas.payment import (
    BillCreate, BillOut, InsuranceOut, InsuranceUpsert,
)

router = APIRouter(tags=["缴费与医保"])


def _my_patient(db: Session, current: User) -> Patient:
    p = db.query(Patient).filter(Patient.user_id == current.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="未找到病人档案")
    return p


def _get_insurance(db: Session, patient_id: int) -> Insurance | None:
    return db.query(Insurance).filter(Insurance.patient_id == patient_id).first()


def _compute(total: float, ratio: float) -> tuple[float, float]:
    """根据报销比例计算 (医保报销额, 个人自付额)。"""
    ratio = max(0.0, min(ratio, 1.0))
    covered = round(total * ratio, 2)
    return covered, round(total - covered, 2)


# ==================== 缴费账单 ====================
@router.get("/bills", response_model=list[BillOut])
def list_bills(
    patient_id: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """病人看自己的账单；管理员可看全部或按病人筛选。医生被拒绝。"""
    if current.role == "patient":
        p = _my_patient(db, current)
        q = db.query(Bill).filter(Bill.patient_id == p.id)
    elif current.role == "admin":
        q = db.query(Bill)
        if patient_id is not None:
            q = q.filter(Bill.patient_id == patient_id)
    else:
        raise HTTPException(status_code=403, detail="无权查看缴费信息")
    if status:
        q = q.filter(Bill.status == status)
    return q.order_by(Bill.created_at.desc()).all()


@router.post("/bills", response_model=BillOut)
def create_bill(
    payload: BillCreate,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("admin")),
):
    """管理员开账单：自动套用病人医保比例，计算报销额与自付额。"""
    patient = db.get(Patient, payload.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="病人不存在")

    ins = _get_insurance(db, patient.id)
    ins_type = ins.insurance_type if ins else "自费"
    ratio = ins.reimburse_ratio if ins else 0.0
    covered, self_paid = _compute(payload.total_amount, ratio)

    bill = Bill(
        patient_id=patient.id, patient_name=patient.name,
        appointment_id=payload.appointment_id, record_id=payload.record_id,
        item=payload.item, total_amount=payload.total_amount,
        insurance_type=ins_type, reimburse_ratio=ratio,
        insurance_covered=covered, self_paid=self_paid,
        status="unpaid", source="manual", created_by=current.id,
    )
    db.add(bill)
    db.commit()
    db.refresh(bill)
    return bill


@router.put("/bills/{bill_id}", response_model=BillOut)
def update_bill(
    bill_id: int,
    payload: BillCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """管理员修改账单（项目/金额），重新计算报销。"""
    bill = db.get(Bill, bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="账单不存在")
    bill.item = payload.item
    bill.total_amount = payload.total_amount
    bill.insurance_covered, bill.self_paid = _compute(
        payload.total_amount, bill.reimburse_ratio
    )
    db.commit()
    db.refresh(bill)
    return bill


@router.post("/bills/{bill_id}/pay", response_model=BillOut)
def pay_bill(
    bill_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """缴费：病人对自己的账单缴费，管理员可代缴。缴费后累加医保报销记录。"""
    bill = db.get(Bill, bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="账单不存在")
    if current.role == "patient":
        p = _my_patient(db, current)
        if bill.patient_id != p.id:
            raise HTTPException(status_code=403, detail="无权操作他人账单")
    elif current.role != "admin":
        raise HTTPException(status_code=403, detail="无权操作")

    if bill.status == "paid":
        raise HTTPException(status_code=400, detail="该账单已缴费")

    bill.status = "paid"
    bill.paid_at = datetime.now()

    # 缴费后累加到医保账户统计
    ins = _get_insurance(db, bill.patient_id)
    if ins:
        ins.total_amount = round(ins.total_amount + bill.total_amount, 2)
        ins.reimbursed_amount = round(
            ins.reimbursed_amount + bill.insurance_covered, 2
        )
    db.commit()
    db.refresh(bill)
    return bill


@router.delete("/bills/{bill_id}")
def delete_bill(
    bill_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    bill = db.get(Bill, bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="账单不存在")
    db.delete(bill)
    db.commit()
    return {"ok": True}


# ==================== 医保 ====================
@router.get("/insurance/me", response_model=InsuranceOut | None)
def my_insurance(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """病人查看自己的医保。"""
    if current.role != "patient":
        raise HTTPException(status_code=403, detail="仅病人本人可查看")
    p = _my_patient(db, current)
    return _get_insurance(db, p.id)


@router.get("/insurance", response_model=list[InsuranceOut])
def list_insurance(
    patient_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """管理员查看医保列表（医生无权）。"""
    q = db.query(Insurance)
    if patient_id is not None:
        q = q.filter(Insurance.patient_id == patient_id)
    return q.all()


@router.put("/insurance/{patient_id}", response_model=InsuranceOut)
def upsert_insurance(
    patient_id: int,
    payload: InsuranceUpsert,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """管理员新增或修改病人医保（不存在则创建）。"""
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="病人不存在")
    ins = _get_insurance(db, patient_id)
    if not ins:
        ins = Insurance(patient_id=patient_id)
        db.add(ins)
    ins.insurance_type = payload.insurance_type
    ins.reimburse_ratio = max(0.0, min(payload.reimburse_ratio, 1.0))
    if payload.total_amount is not None:
        ins.total_amount = payload.total_amount
    if payload.reimbursed_amount is not None:
        ins.reimbursed_amount = payload.reimbursed_amount
    db.commit()
    db.refresh(ins)
    return ins
