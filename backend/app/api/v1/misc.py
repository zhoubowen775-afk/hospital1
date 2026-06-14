"""医生作品（在线创作）。医保与缴费由 billing.py 负责（权限更严格）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import Doctor, DoctorArticle, KnowledgeDocument, Patient, User
from app.schemas.knowledge import ArticleIn, ArticleOut
from app.services import rag_service

router = APIRouter(tags=["医生作品"])


# ---------------- 医生作品 ----------------
@router.get("/articles", response_model=list[ArticleOut])
def list_articles(
    doctor_id: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(DoctorArticle)
    if doctor_id is not None:
        q = q.filter(DoctorArticle.doctor_id == doctor_id)
    if status:
        q = q.filter(DoctorArticle.status == status)
    return q.order_by(DoctorArticle.updated_at.desc()).all()


@router.get("/articles/{article_id}", response_model=ArticleOut)
def get_article(article_id: int, db: Session = Depends(get_db)):
    a = db.get(DoctorArticle, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")
    return a


def _current_doctor(db: Session, current: User) -> Doctor:
    doc = db.query(Doctor).filter(Doctor.user_id == current.id).first()
    if not doc:
        raise HTTPException(status_code=403, detail="当前账号不是医生")
    return doc


@router.post("/articles", response_model=ArticleOut)
def create_article(
    payload: ArticleIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("doctor")),
):
    doc = _current_doctor(db, current)
    a = DoctorArticle(doctor_id=doc.id, **payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    _maybe_sync(db, a)
    return a


@router.put("/articles/{article_id}", response_model=ArticleOut)
def update_article(
    article_id: int,
    payload: ArticleIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("doctor")),
):
    a = db.get(DoctorArticle, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")
    for k, v in payload.model_dump().items():
        setattr(a, k, v)
    db.commit()
    db.refresh(a)
    _maybe_sync(db, a)
    return a


def _maybe_sync(db: Session, article: DoctorArticle) -> None:
    """已发布的作品自动同步进知识库并向量化。"""
    if article.status != "published" or article.synced:
        return
    doc = KnowledgeDocument(
        title=article.title, category="doctor", source_type="online",
        file_type="article", content=article.content,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    rag_service.index_document(db, doc)
    article.synced = 1
    db.commit()
