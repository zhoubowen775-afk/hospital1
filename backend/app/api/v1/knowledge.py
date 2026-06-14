"""医疗知识库：上传/录入文档、列表、语义检索、向量库管理。"""
import os

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import DocumentChunk, KnowledgeDocument, User
from app.schemas.knowledge import KnowledgeCreate, KnowledgeOut, SearchRequest
from app.services import rag_service
from app.services.vector_store import get_store

router = APIRouter(prefix="/knowledge", tags=["知识库"])

# 用户上传文件
#        ↓
# _parse_file()
#        ↓
# 得到纯文本
#        ↓
# Document(text)
#        ↓
# 切分 Chunk
#        ↓
# Embedding
#        ↓
# 向量数据库
#        ↓
# 检索
#        ↓
# LLM 回答
def _parse_file(path: str, file_type: str) -> str:
    """解析上传文件为纯文本。pdf/word 依赖可选库，缺失时给出提示。"""
    try:
        if file_type in ("txt", "md", "markdown"):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        if file_type == "pdf":
            from pypdf import PdfReader  # 懒加载
            reader = PdfReader(path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if file_type in ("doc", "docx", "word"):
            import docx  # python-docx
            d = docx.Document(path)
            return "\n".join(p.text for p in d.paragraphs)
    except Exception as e:
        return f"[文件解析失败：{e}，请安装对应解析库或改用 TXT/Markdown]"
    return ""


@router.get("", response_model=list[KnowledgeOut])
def list_knowledge(
    category: str | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(KnowledgeDocument)
    if category:
        q = q.filter(KnowledgeDocument.category == category)
    if keyword:
        q = q.filter(KnowledgeDocument.title.like(f"%{keyword}%"))
    return q.order_by(KnowledgeDocument.id.desc()).all()


@router.get("/{doc_id}")
def get_knowledge(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {
        "id": doc.id, "title": doc.title, "category": doc.category,
        "content": doc.content, "chunk_count": doc.chunk_count,
        "embed_status": doc.embed_status,
    }


@router.post("", response_model=KnowledgeOut)
def create_knowledge(
    payload: KnowledgeCreate,
    db: Session = Depends(get_db),
    current: User = Depends(require_role("admin", "doctor")),
):
    """在线录入知识文本并即时向量化。"""
    doc = KnowledgeDocument(
        title=payload.title, category=payload.category,
        source_type="online", file_type="text",
        content=payload.content, uploader_id=current.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    rag_service.index_document(db, doc)
    db.refresh(doc)
    return doc


@router.post("/upload", response_model=KnowledgeOut)
def upload_knowledge(
    file: UploadFile = File(...),
    title: str = Form(""),
    category: str = Form("medical"),
    db: Session = Depends(get_db),
    current: User = Depends(require_role("admin", "doctor")),
):
    """上传文件 → 解析 → 切片 → Embedding → 写入向量库。"""
    os.makedirs(settings.upload_path, exist_ok=True)
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    save_path = os.path.join(settings.upload_path, file.filename or "upload")
    with open(save_path, "wb") as f:
        f.write(file.file.read())

    content = _parse_file(save_path, ext)
    doc = KnowledgeDocument(
        title=title or (file.filename or "未命名文档"),
        category=category, source_type="upload", file_type=ext,
        file_path=save_path, content=content, uploader_id=current.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    rag_service.index_document(db, doc)
    db.refresh(doc)
    return doc


@router.post("/search")
def search_knowledge(payload: SearchRequest, db: Session = Depends(get_db)):
    """语义检索（RAG 召回）。"""
    hits = rag_service.retrieve(
        payload.query, top_k=payload.top_k, category=payload.category
    )
    return {"results": hits}


@router.delete("/{doc_id}")
def delete_knowledge(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    doc = db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    rag_service.remove_document(db, doc_id)
    db.delete(doc)
    db.commit()
    return {"ok": True}


@router.post("/{doc_id}/reindex")
def reindex(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """重建某文档向量索引。"""
    doc = db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    rag_service.remove_document(db, doc_id)
    count = rag_service.index_document(db, doc)
    return {"ok": True, "chunk_count": count}


@router.get("/vector/stats")
def vector_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """向量库统计。"""
    return {
        "vector_driver": settings.vector_driver,
        "vector_count": get_store().count(),
        "document_count": db.query(KnowledgeDocument).count(),
        "chunk_count": db.query(DocumentChunk).count(),
    }
