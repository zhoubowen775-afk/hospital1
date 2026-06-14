"""管理员：Excel 批量导入 / 导出。openpyxl 懒加载，未安装时给出提示。"""
import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.core.security import hash_password
from app.models import Doctor, Patient, User

router = APIRouter(prefix="/admin", tags=["管理员"])


@router.post("/import/{entity}")
def import_excel(
    entity: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """entity = doctors | patients。Excel 首行为表头。"""
    try:
        import openpyxl
    except ImportError:
        raise HTTPException(
            status_code=500, detail="未安装 openpyxl，请 pip install openpyxl"
        )
    wb = openpyxl.load_workbook(io.BytesIO(file.file.read()))
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {"imported": 0}
    headers = [str(h).strip() if h else "" for h in rows[0]]

    imported = 0
    for row in rows[1:]:
        data = {headers[i]: row[i] for i in range(len(headers))}
        name = str(data.get("name") or data.get("姓名") or "").strip()
        if not name:
            continue
        username = str(data.get("username") or
                       (("doc_" if entity == "doctors" else "pat_") + name))
        if db.query(User).filter(User.username == username).first():
            continue
        role = "doctor" if entity == "doctors" else "patient"
        user = User(username=username,
                    password_hash=hash_password("123456"),
                    role=role, real_name=name)
        db.add(user)
        db.flush()
        if entity == "doctors":
            db.add(Doctor(
                user_id=user.id, name=name,
                title=str(data.get("title") or data.get("职称") or ""),
                specialty=str(data.get("specialty") or data.get("擅长") or ""),
            ))
        else:
            db.add(Patient(
                user_id=user.id, name=name,
                phone=str(data.get("phone") or data.get("电话") or ""),
            ))
        imported += 1
    db.commit()
    return {"imported": imported}


@router.get("/export/{entity}")
def export_excel(
    entity: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """导出 doctors | patients 为 Excel。"""
    try:
        import openpyxl
    except ImportError:
        raise HTTPException(
            status_code=500, detail="未安装 openpyxl，请 pip install openpyxl"
        )
    wb = openpyxl.Workbook()
    ws = wb.active
    if entity == "doctors":
        ws.append(["id", "name", "title", "education", "specialty"])
        for d in db.query(Doctor).all():
            ws.append([d.id, d.name, d.title, d.education, d.specialty])
    else:
        ws.append(["id", "name", "gender", "phone", "id_card"])
        for p in db.query(Patient).all():
            ws.append([p.id, p.name, p.gender, p.phone, p.id_card])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={entity}.xlsx"},
    )
