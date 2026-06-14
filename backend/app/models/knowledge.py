"""知识库相关表：知识文档、文档切片、医生作品。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_document"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    # 知识类别：medical 医学知识 / case 病例知识 / doctor 医生知识 / insurance 医保知识
    category: Mapped[str] = mapped_column(String(32), default="medical", index=True)
    source_type: Mapped[str] = mapped_column(String(16), default="upload")  # upload/online
    file_type: Mapped[str] = mapped_column(String(16), default="")          # pdf/word/md/txt
    file_path: Mapped[str] = mapped_column(String(512), default="")
    content: Mapped[str] = mapped_column(Text, default="")                   # 解析后的全文
    uploader_id: Mapped[int | None] = mapped_column(
        ForeignKey("user.id"), nullable=True
    )
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    # 向量化状态：pending / done / failed
    embed_status: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DocumentChunk(Base):
    __tablename__ = "document_chunk"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_document.id"), index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    content: Mapped[str] = mapped_column(Text, default="")
    # 向量库中的 id（便于删除/重建）
    vector_id: Mapped[str] = mapped_column(String(64), default="", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DoctorArticle(Base):
    """医生在线创作的作品/文章。"""
    __tablename__ = "doctor_article"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    # 类型：article 医疗文章 / case 病例总结 / paper 学术论文 / guideline 诊疗规范
    article_type: Mapped[str] = mapped_column(String(32), default="article")
    content: Mapped[str] = mapped_column(Text, default="")          # 富文本/Markdown
    cover: Mapped[str] = mapped_column(String(255), default="")
    # 状态：draft 草稿 / published 已发布
    status: Mapped[str] = mapped_column(String(16), default="draft", index=True)
    # 是否已同步进知识库
    synced: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
