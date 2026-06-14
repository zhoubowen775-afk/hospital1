"""AI 能力：智能问诊、医生辅助诊疗、相似病例推荐、知识问答。"""
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import (
    CaseLibrary, ChatHistory, Department, Doctor, DoctorArticle, User,
)
from app.schemas.knowledge import ChatRequest, ChatResponse, DiagnoseRequest
from app.services import ai_service, rag_service
from app.services.embedding_service import cosine_similarity, embed_text

router = APIRouter(prefix="/ai", tags=["AI能力"])


def _enrich_author(db: Session, references: list[dict]) -> list[dict]:
    """为「医生著作」类引用补上作者医生姓名。"""
    for ref in references:
        if ref.get("category") == "doctor" and ref.get("title"):
            art = db.query(DoctorArticle).filter(
                DoctorArticle.title == ref["title"]
            ).first()
            if art:
                doc = db.get(Doctor, art.doctor_id)
                if doc:
                    ref["author"] = doc.name
    return references


def _recommend_doctors(db: Session, text: str, top_k: int = 3) -> list[dict]:
    """根据病情，匹配医生擅长领域，推荐主治医师。"""
    doctors = db.query(Doctor).all()
    if not doctors:
        return []
    dept_map = {d.id: d.name for d in db.query(Department).all()}
    qv = embed_text(text)
    scored = []
    for d in doctors:
        basis = f"{d.specialty} {d.intro}".strip()
        if not basis:
            continue
        score = cosine_similarity(qv, embed_text(basis))
        scored.append((score, d))
    scored.sort(key=lambda x: x[0], reverse=True)
    result = []
    for score, d in scored[:top_k]:
        if score <= 0:
            continue
        result.append({
            "id": d.id, "name": d.name, "title": d.title,
            "department": dept_map.get(d.department_id, ""),
            "specialty": d.specialty, "score": round(score, 4),
        })
    return result


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """智能问诊：RAG 知识库建议 + 大模型回答 + 医生著作来源 + 推荐主治医师。"""
    session_id = payload.session_id or uuid.uuid4().hex
    db.add(ChatHistory(
        user_id=current.id, session_id=session_id, scene=payload.scene,
        role="user", content=payload.message,
    ))
    result = rag_service.answer_with_rag(
        payload.message, category=payload.category
    )
    references = _enrich_author(db, result["references"])

    # 问诊场景额外推荐主治医师
    recommended = []
    if payload.scene == "consult":
        recommended = _recommend_doctors(db, payload.message)

    db.add(ChatHistory(
        user_id=current.id, session_id=session_id, scene=payload.scene,
        role="assistant", content=result["answer"],
    ))
    db.commit()
    return ChatResponse(
        answer=result["answer"],
        references=references,
        recommended_doctors=recommended,
        session_id=session_id,
    )


@router.post("/diagnose")
def diagnose(
    payload: DiagnoseRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """医生辅助诊疗 / 病情分析：检索知识库 + 相似病例 + 大模型综合输出。"""
    similar = _similar_cases(db, payload.symptoms, top_k=3)
    knowledge_hits = rag_service.retrieve(payload.symptoms, top_k=4)

    context_parts = []
    if knowledge_hits:
        context_parts.append("【知识库资料】\n" + "\n".join(
            f"- {h['document'][:200]}" for h in knowledge_hits
        ))
    if similar:
        context_parts.append("【相似历史病例】\n" + "\n".join(
            f"- {c['title']}（{c['disease']}）：{c['treatment'][:120]}"
            for c in similar
        ))
    context = "\n\n".join(context_parts)

    prompt = (
        f"患者病情描述：{payload.symptoms}\n\n"
        "请基于参考资料给出：1) 初步诊断/疾病预测 2) 推荐检查 3) 治疗建议 4) 风险分析。"
    )
    answer = ai_service.chat([{"role": "user", "content": prompt}],
                             context=context or None)
    return {
        "analysis": answer,
        "similar_cases": similar,
        "references": [
            {"title": h["metadata"].get("title", ""),
             "snippet": h["document"][:200], "score": round(h["score"], 4)}
            for h in knowledge_hits
        ],
    }


@router.post("/similar-cases")
def similar_cases(
    payload: DiagnoseRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """相似病例推荐（Embedding 向量检索 TopK）。"""
    return {"cases": _similar_cases(db, payload.symptoms, top_k=5)}


def _similar_cases(db: Session, symptoms: str, top_k: int = 5) -> list[dict]:
    cases = db.query(CaseLibrary).all()
    if not cases:
        return []
    qv = embed_text(symptoms)
    scored = []
    for c in cases:
        text = f"{c.disease} {c.symptoms} {c.diagnosis}"
        score = cosine_similarity(qv, embed_text(text))
        scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "id": c.id, "title": c.title, "disease": c.disease,
            "symptoms": c.symptoms, "diagnosis": c.diagnosis,
            "treatment": c.treatment, "outcome": c.outcome,
            "score": round(score, 4),
        }
        for score, c in scored[:top_k]
    ]


@router.get("/history")
def chat_history(
    session_id: str | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    q = db.query(ChatHistory).filter(ChatHistory.user_id == current.id)
    if session_id:
        q = q.filter(ChatHistory.session_id == session_id)
    rows = q.order_by(ChatHistory.created_at).limit(100).all()
    return [
        {"role": r.role, "content": r.content, "scene": r.scene,
         "session_id": r.session_id, "created_at": r.created_at}
        for r in rows
    ]
