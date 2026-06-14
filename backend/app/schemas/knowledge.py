"""知识库、医生作品、AI 相关 schema。"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


# ---------- 知识文档 ----------
class KnowledgeOut(BaseModel):
    id: int
    title: str
    category: str
    source_type: str
    file_type: str
    chunk_count: int
    embed_status: str
    created_at: datetime

    class Config:
        from_attributes = True


class KnowledgeCreate(BaseModel):
    """在线编写/手动录入知识。"""
    title: str
    category: str = "medical"
    content: str


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    category: Optional[str] = None


# ---------- 医生作品 ----------
class ArticleIn(BaseModel):
    title: str
    article_type: str = "article"
    content: str = ""
    cover: str = ""
    status: str = "draft"


class ArticleOut(BaseModel):
    id: int
    doctor_id: int
    title: str
    article_type: str
    content: str
    cover: str
    status: str
    synced: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------- AI ----------
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    scene: str = "consult"          # consult / qa
    category: Optional[str] = None


class DiagnoseRequest(BaseModel):
    """医生辅助诊疗 / 病人病情分析。"""
    symptoms: str
    patient_id: Optional[int] = None


class Reference(BaseModel):
    title: str
    score: float
    snippet: str
    category: str = "medical"           # medical/case/doctor/insurance
    author: Optional[str] = None        # 若为医生著作，作者医生姓名


class RecommendedDoctor(BaseModel):
    id: int
    name: str
    title: str
    department: str = ""
    specialty: str = ""
    score: float


class ChatResponse(BaseModel):
    answer: str
    references: List[Reference] = []
    recommended_doctors: List[RecommendedDoctor] = []
    session_id: Optional[str] = None
