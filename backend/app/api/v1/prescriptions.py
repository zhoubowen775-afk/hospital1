"""处方管理：医生从药品库选药开处方，自动扣减库存，可自动生成缴费账单。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import (
    Bill, Doctor, Insurance, Medicine, Patient, Prescription,
    PrescriptionItem, StockLog, User,
)
from app.schemas.prescription import (
    MedicineOption, PrescriptionCreate, PrescriptionItemOut, PrescriptionOut,
)

router = APIRouter(prefix="/prescriptions", tags=["处方"])


def _current_doctor(db: Session, current: User) -> Doctor:
    doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
    if not doc:
        raise HTTPException(status_code=403, detail="当前账号不是医生")
    return doc


@router.get("/medicine-options", response_model=list[MedicineOption])
def medicine_options(
    keyword: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("doctor", "admin")),
):
    """开处方时可选的药品（仅返回有库存的，医生/管理员可见）。"""
    q = db.query(Medicine).filter(Medicine.stock > 0, Medicine.category == "drug")
    if keyword:
        q = q.filter(Medicine.name.like(f"%{keyword}%"))
    return q.order_by(Medicine.name).all()


@router.get("", response_model=list[PrescriptionOut])
def list_prescriptions(
    patient_id: int | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """病人看自己的；医生看自己开的；管理员看全部。"""
    q = db.query(Prescription)
    if current.role == "patient":
        p = db.query(Patient).filter(Patient.user_id == current.id).first()
        q = q.filter(Prescription.patient_id == (p.id if p else -1))
    elif current.role == "doctor":
        doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
        q = q.filter(Prescription.doctor_id == (doc.id if doc else -1))
    elif current.role == "admin":
        if patient_id is not None:
            q = q.filter(Prescription.patient_id == patient_id)
    rows = q.order_by(Prescription.created_at.desc()).all()
    result = []
    for pres in rows:
        items = db.query(PrescriptionItem).filter(
            PrescriptionItem.prescription_id == pres.id
        ).all()
        out = PrescriptionOut.model_validate(pres)
        out.items = [PrescriptionItemOut.model_validate(i) for i in items]
        result.append(out)
    return result


@router.get("/{pres_id}", response_model=PrescriptionOut)
def get_prescription(
    pres_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    pres = db.get(Prescription, pres_id)
    if not pres:
        raise HTTPException(status_code=404, detail="处方不存在")
    out = PrescriptionOut.model_validate(pres)
    items = db.query(PrescriptionItem).filter(
        PrescriptionItem.prescription_id == pres.id
    ).all()
    out.items = [PrescriptionItemOut.model_validate(i) for i in items]
    return out


@router.post("", response_model=PrescriptionOut)
def create_prescription(
    payload: PrescriptionCreate,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("doctor")),
):
    """开处方：校验库存→扣减库存→记流水→生成处方→可选生成账单。"""
    doc = _current_doctor(db, current)
    patient = db.get(Patient, payload.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="病人不存在")
    if not payload.items:
        raise HTTPException(status_code=400, detail="处方至少包含一种药品")

    # 先校验全部库存充足（避免部分扣减）
    meds = {}
    for it in payload.items:
        med = db.get(Medicine, it.medicine_id)
        if not med:
            raise HTTPException(status_code=404, detail=f"药品 {it.medicine_id} 不存在")
        if it.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"{med.name} 数量必须大于0")
        if med.stock < it.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"{med.name} 库存不足（现有 {med.stock}，需 {it.quantity}）",
            )
        meds[it.medicine_id] = med

    # 创建处方
    pres = Prescription(
        patient_id=patient.id, patient_name=patient.name,
        doctor_id=doc.id, doctor_name=doc.name,
        record_id=payload.record_id, diagnosis=payload.diagnosis,
        note=payload.note,
    )
    db.add(pres)
    db.flush()

    total = 0.0
    for it in payload.items:
        med = meds[it.medicine_id]
        subtotal = round(med.price * it.quantity, 2)
        total += subtotal
        # 扣库存 + 记出库流水
        med.stock -= it.quantity
        db.add(StockLog(
            medicine_id=med.id, medicine_name=med.name, change_type="out",
            quantity=it.quantity, stock_after=med.stock,
            operator_id=current.id, note=f"处方发药#{pres.id}",
        ))
        db.add(PrescriptionItem(
            prescription_id=pres.id, medicine_id=med.id, medicine_name=med.name,
            spec=med.spec, unit=med.unit, price=med.price,
            quantity=it.quantity, subtotal=subtotal, usage=it.usage,
        ))
    pres.total_amount = round(total, 2)

    # 自动生成缴费账单（套医保）
    if payload.generate_bill and total > 0:
        ins = db.query(Insurance).filter(
            Insurance.patient_id == patient.id
        ).first()
        ratio = max(0.0, min(ins.reimburse_ratio if ins else 0.0, 1.0))
        covered = round(total * ratio, 2)
        bill = Bill(
            patient_id=patient.id, patient_name=patient.name,
            record_id=payload.record_id,
            item=f"处方药费#{pres.id}", total_amount=round(total, 2),
            insurance_type=ins.insurance_type if ins else "自费",
            reimburse_ratio=ratio, insurance_covered=covered,
            self_paid=round(total - covered, 2),
            status="unpaid", source="auto", created_by=current.id,
        )
        db.add(bill)
        db.flush()
        pres.bill_id = bill.id

    db.commit()
    db.refresh(pres)
    return get_prescription(pres.id, db, current)
