"""医药物品管理（仅管理员）：CRUD + 出入库 + Excel 批量导入。"""
import io

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models import Medicine, StockLog, User
from app.schemas.medicine import (
    MedicineIn, MedicineOut, MedicineUpdate, StockChange, StockLogOut,
)

router = APIRouter(prefix="/medicines", tags=["医药物品"])


def _to_float(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _to_int(v, default=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


@router.get("", response_model=list[MedicineOut])
def list_medicines(
    keyword: str | None = Query(None),
    category: str | None = Query(None),
    low_stock: bool | None = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    q = db.query(Medicine)
    if keyword:
        q = q.filter(Medicine.name.like(f"%{keyword}%"))
    if category:
        q = q.filter(Medicine.category == category)
    items = q.order_by(Medicine.id).all()
    if low_stock:
        items = [m for m in items if m.stock <= m.warn_threshold]
    return items


@router.post("", response_model=MedicineOut)
def create_medicine(
    payload: MedicineIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("admin")),
):
    med = Medicine(**payload.model_dump())
    db.add(med)
    db.flush()
    # 初始库存 > 0 记一条入库流水
    if med.stock > 0:
        db.add(StockLog(
            medicine_id=med.id, medicine_name=med.name, change_type="in",
            quantity=med.stock, stock_after=med.stock,
            operator_id=current.id, note="初始入库",
        ))
    db.commit()
    db.refresh(med)
    return med


@router.put("/{med_id}", response_model=MedicineOut)
def update_medicine(
    med_id: int,
    payload: MedicineUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    med = db.get(Medicine, med_id)
    if not med:
        raise HTTPException(status_code=404, detail="物品不存在")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(med, k, v)
    db.commit()
    db.refresh(med)
    return med


@router.delete("/{med_id}")
def delete_medicine(
    med_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    med = db.get(Medicine, med_id)
    if not med:
        raise HTTPException(status_code=404, detail="物品不存在")
    db.delete(med)
    db.commit()
    return {"ok": True}


@router.post("/{med_id}/stock", response_model=MedicineOut)
def change_stock(
    med_id: int,
    payload: StockChange,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("admin")),
):
    """出入库：change_type=in 增加库存，out 减少库存。"""
    med = db.get(Medicine, med_id)
    if not med:
        raise HTTPException(status_code=404, detail="物品不存在")
    if payload.quantity <= 0:
        raise HTTPException(status_code=400, detail="数量必须大于0")

    if payload.change_type == "in":
        med.stock += payload.quantity
    elif payload.change_type == "out":
        if med.stock < payload.quantity:
            raise HTTPException(status_code=400, detail=f"库存不足，当前仅 {med.stock}")
        med.stock -= payload.quantity
    else:
        raise HTTPException(status_code=400, detail="change_type 只能是 in 或 out")

    db.add(StockLog(
        medicine_id=med.id, medicine_name=med.name,
        change_type=payload.change_type, quantity=payload.quantity,
        stock_after=med.stock, operator_id=current.id, note=payload.note,
    ))
    db.commit()
    db.refresh(med)
    return med


@router.get("/{med_id}/logs", response_model=list[StockLogOut])
def stock_logs(
    med_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    return (
        db.query(StockLog)
        .filter(StockLog.medicine_id == med_id)
        .order_by(StockLog.created_at.desc())
        .limit(50)
        .all()
    )


# 中文表头 → 字段名映射
_HEADER_MAP = {
    "名称": "name", "类别": "category", "规格": "spec", "单位": "unit",
    "厂家": "manufacturer", "生产厂家": "manufacturer", "单价": "price",
    "库存": "stock", "预警线": "warn_threshold", "备注": "note",
}
_CAT_MAP = {"药品": "drug", "耗材": "consumable", "器械": "device"}


@router.get("/template/download")
def download_template(_: User = Depends(require_role("admin"))):
    """下载 Excel 导入模板。"""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "药品导入模板"
    ws.append(["名称", "类别", "规格", "单位", "厂家", "单价", "库存", "预警线"])
    ws.append(["示例-阿莫西林胶囊", "药品", "0.25g*24粒", "盒", "华北制药", 18.5, 100, 30])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=medicine_template.xlsx"},
    )


@router.post("/import")
def import_medicines(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current: User = Depends(require_role("admin")),
):
    """Excel 批量导入药品/物品。首行表头（名称/类别/规格/单位/厂家/单价/库存/预警线）。
    同名物品视为已存在则跳过。"""
    try:
        import openpyxl
    except ImportError:
        raise HTTPException(status_code=500, detail="未安装 openpyxl，请 pip install openpyxl")

    wb = openpyxl.load_workbook(io.BytesIO(file.file.read()))
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {"imported": 0, "skipped": 0}

    headers = [_HEADER_MAP.get(str(h).strip(), str(h).strip() if h else "") for h in rows[0]]
    imported = skipped = 0
    for row in rows[1:]:
        data = {headers[i]: row[i] for i in range(len(headers)) if i < len(row)}
        name = str(data.get("name") or "").strip()
        if not name:
            continue
        if db.query(Medicine).filter(Medicine.name == name).first():
            skipped += 1
            continue
        cat = str(data.get("category") or "药品").strip()
        cat = _CAT_MAP.get(cat, cat if cat in ("drug", "consumable", "device") else "drug")
        stock = _to_int(data.get("stock"))
        med = Medicine(
            name=name, category=cat,
            spec=str(data.get("spec") or ""), unit=str(data.get("unit") or ""),
            manufacturer=str(data.get("manufacturer") or ""),
            price=_to_float(data.get("price")), stock=stock,
            warn_threshold=_to_int(data.get("warn_threshold"), 10),
            note=str(data.get("note") or ""),
        )
        db.add(med)
        db.flush()
        if stock > 0:
            db.add(StockLog(
                medicine_id=med.id, medicine_name=med.name, change_type="in",
                quantity=stock, stock_after=stock, operator_id=current.id,
                note="Excel导入入库",
            ))
        imported += 1
    db.commit()
    return {"imported": imported, "skipped": skipped}
