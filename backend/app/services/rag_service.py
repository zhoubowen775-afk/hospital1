"""RAG 服务：文档切片、写入向量库、检索、构建 Prompt 并调用大模型。"""
from __future__ import annotations

import re
import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import DocumentChunk, KnowledgeDocument
from app.services import ai_service
from app.services.embedding_service import embed_text, embed_texts
from app.services.vector_store import get_store


def split_text(text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
    """按段落 + 长度切片，带少量重叠以保留上下文。"""
    text = (text or "").strip()
    if not text:
        return []
    paragraphs = re.split(r"\n\s*\n", text)
    chunks: List[str] = []
    buf = ""
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if len(buf) + len(p) <= chunk_size:
            buf = f"{buf}\n{p}" if buf else p
        else:
            if buf:
                chunks.append(buf)
            if len(p) <= chunk_size:
                buf = p
            else:
                # 超长段落按定长滑窗切
                start = 0
                while start < len(p):
                    chunks.append(p[start:start + chunk_size])
                    start += chunk_size - overlap
                buf = ""
    if buf:
        chunks.append(buf)
    return chunks


def index_document(db: Session, doc: KnowledgeDocument) -> int:
    """对一篇知识文档切片 + 向量化 + 写入向量库与切片表。返回切片数。"""
    chunks = split_text(doc.content)
    if not chunks:
        doc.embed_status = "done"
        doc.chunk_count = 0
        db.commit()
        return 0

    embeddings = embed_texts(chunks)
    store = get_store()
    ids, metas = [], []
    for i, chunk in enumerate(chunks):
        vid = f"doc{doc.id}-{i}-{uuid.uuid4().hex[:8]}"
        ids.append(vid)
        metas.append({
            "document_id": doc.id,
            "category": doc.category,
            "title": doc.title,
            "chunk_index": i,
        })
        db.add(DocumentChunk(
            document_id=doc.id, chunk_index=i, content=chunk, vector_id=vid
        ))
    store.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metas)

    doc.chunk_count = len(chunks)
    doc.embed_status = "done"
    db.commit()
    return len(chunks)


def rebuild_index_from_db(db: Session) -> int:
    """从数据库切片表重建向量索引。

    内存向量库进程重启即清空，因此服务启动时需用 DB 中已存的切片
    重新嵌入并写回向量库，保证检索结果与数据一致。返回写入切片数。
    """
    chunks = db.query(DocumentChunk).all()
    if not chunks:
        return 0
    docs = {d.id: d for d in db.query(KnowledgeDocument).all()}
    texts = [c.content for c in chunks]
    embeddings = embed_texts(texts)
    store = get_store()
    ids, metas = [], []
    for i, c in enumerate(chunks):
        vid = c.vector_id or f"doc{c.document_id}-{c.chunk_index}"
        ids.append(vid)
        d = docs.get(c.document_id)
        metas.append({
            "document_id": c.document_id,
            "category": d.category if d else "medical",
            "title": d.title if d else "",
            "chunk_index": c.chunk_index,
        })
    store.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metas)
    return len(chunks)


def remove_document(db: Session, doc_id: int) -> None:
    """从向量库与切片表删除某文档的所有切片。"""
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == doc_id
    ).all()
    vids = [c.vector_id for c in chunks if c.vector_id]
    if vids:
        get_store().delete(vids)
    for c in chunks:
        db.delete(c)
    db.commit()


def retrieve(query: str, top_k: int = 5, category: Optional[str] = None) -> List[dict]:
    """语义检索：返回 TopK 命中切片。"""
    emb = embed_text(query)
    where = {"category": category} if category else None
    return get_store().query(emb, top_k=top_k, where=where)


def answer_with_rag(
    query: str,
    messages: Optional[List[dict]] = None,
    top_k: int = 5,
    category: Optional[str] = None,
) -> dict:
    """完整 RAG：检索 → 构建上下文 → 调用大模型。返回回答与引用。"""
    hits = retrieve(query, top_k=top_k, category=category)
    context = "\n\n".join(
        f"[资料{i + 1}｜{h['metadata'].get('title', '')}] {h['document']}"
        for i, h in enumerate(hits)
    )
    msgs = messages or [{"role": "user", "content": query}]
    reply = ai_service.chat(msgs, context=context or None)
    return {
        "answer": reply,
        "references": [
            {
                "title": h["metadata"].get("title", ""),
                "score": round(h["score"], 4),
                "snippet": h["document"][:200],
            }
            for h in hits
        ],
    }
