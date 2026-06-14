"""生成医生头像（本地 SVG，温暖渐变 + 姓氏）并扩充演示数据。

- 头像写入 frontend/public/avatars/{username}.svg，医生 photo 字段指向 /avatars/xxx.svg
- 同时补充更多病例库、知识文档，让系统数据更丰富

用法：python seed_extra.py
"""
import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.core.database import SessionLocal
import app.models  # noqa: F401
from app.models import CaseLibrary, Doctor, KnowledgeDocument, User
from app.services import rag_service

# 头像输出目录：前端 public/avatars（dev 与打包后都能访问）
AVATAR_DIR = Path(__file__).resolve().parent.parent / "frontend" / "public" / "avatars"

# 温暖色系渐变（与平台主题一致），按医生轮换
GRADIENTS = [
    ("#ff9a6c", "#f2795b"),
    ("#ffb259", "#ff8a5b"),
    ("#ff7e87", "#ff5e7e"),
    ("#f6a96b", "#ee7752"),
    ("#7bd3a0", "#52b788"),
    ("#6ec6ff", "#4d96ff"),
    ("#c79bff", "#9d7bff"),
    ("#ffc15e", "#ff9a3c"),
]


def make_avatar_svg(initial: str, c1: str, c2: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" '
        'viewBox="0 0 160 160">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{c1}"/>'
        f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
        '<rect width="160" height="160" rx="80" fill="url(#g)"/>'
        f'<text x="80" y="84" font-size="72" fill="#ffffff" '
        'font-family="Microsoft YaHei, PingFang SC, sans-serif" font-weight="600" '
        f'text-anchor="middle" dominant-baseline="central">{initial}</text>'
        '</svg>'
    )


def gen_avatars(db) -> int:
    os.makedirs(AVATAR_DIR, exist_ok=True)
    docs = db.query(Doctor).order_by(Doctor.id).all()
    count = 0
    for i, d in enumerate(docs):
        user = db.get(User, d.user_id)
        username = user.username if user else f"doctor{d.id}"
        initial = (d.name or "医")[0]
        c1, c2 = GRADIENTS[i % len(GRADIENTS)]
        svg = make_avatar_svg(initial, c1, c2)
        (AVATAR_DIR / f"{username}.svg").write_text(svg, encoding="utf-8")
        d.photo = f"/avatars/{username}.svg"
        count += 1
    db.commit()
    return count


def add_cases(db) -> int:
    cases = [
        ("慢性胃炎调理案例", "慢性胃炎", "上腹隐痛、餐后饱胀、嗳气反酸",
         "慢性非萎缩性胃炎", "抑酸护胃+根除幽门螺杆菌+饮食调理", "症状明显改善"),
        ("偏头痛反复发作", "偏头痛", "单侧搏动性头痛、畏光、恶心",
         "无先兆偏头痛", "急性期止痛+预防用药+规律作息", "发作频率下降"),
        ("社区获得性肺炎", "肺炎", "发热、咳嗽咳痰、胸痛、气促",
         "社区获得性肺炎", "经验性抗感染+对症支持+复查胸片", "炎症吸收，治愈出院"),
        ("甲状腺结节随访", "甲状腺结节", "颈部肿物、无痛、体检发现",
         "良性甲状腺结节", "定期超声随访+TSH监测", "结节稳定无变化"),
        ("过敏性皮炎", "过敏性皮炎", "皮肤红斑、瘙痒、脱屑",
         "接触性过敏性皮炎", "脱离过敏原+抗组胺+外用药膏", "皮疹消退"),
        ("缺铁性贫血", "贫血", "乏力、面色苍白、头晕心悸",
         "缺铁性贫血", "补铁治疗+查找失血原因+饮食指导", "血红蛋白回升"),
    ]
    n = 0
    for title, dis, sym, diag, treat, out in cases:
        if db.query(CaseLibrary).filter(CaseLibrary.title == title).first():
            continue
        db.add(CaseLibrary(title=title, disease=dis, symptoms=sym,
                           diagnosis=diag, treatment=treat, outcome=out))
        n += 1
    db.commit()
    return n


def add_knowledge(db) -> int:
    docs = [
        ("常见慢性病自我管理手册", "medical",
         "慢性病（高血压、糖尿病、冠心病等）需要长期自我管理。核心要点：\n\n"
         "1. 规律服药，不擅自停药或改量；\n2. 定期监测关键指标（血压、血糖、血脂）并记录；\n"
         "3. 健康饮食：低盐低脂、控糖、多蔬果；\n4. 适度运动，控制体重；\n"
         "5. 戒烟限酒、规律作息、心理平衡；\n6. 按时复诊，与医生保持沟通。"),
        ("健康体检报告解读常识", "medical",
         "体检报告中常见指标解读：\n\n血压：理想<120/80 mmHg；空腹血糖：正常3.9-6.1 mmol/L；\n"
         "血脂：关注总胆固醇、低密度脂蛋白；肝功能：ALT/AST反映肝细胞情况；\n"
         "肾功能：肌酐、尿素氮；血常规：白细胞、血红蛋白、血小板。\n\n"
         "单项轻度异常不必过度紧张，建议结合临床、定期复查，必要时专科就诊。"),
        ("儿童疫苗接种时间表说明", "medical",
         "儿童免疫规划疫苗按月龄接种。家长注意：接种前告知医生孩子健康状况；\n"
         "发热、急性病期间暂缓接种；接种后留观30分钟；接种部位短暂红肿属正常反应。\n\n"
         "按时接种是预防传染病最经济有效的手段，请保管好预防接种证。"),
    ]
    n = 0
    for title, cat, content in docs:
        if db.query(KnowledgeDocument).filter(KnowledgeDocument.title == title).first():
            continue
        doc = KnowledgeDocument(title=title, category=cat, source_type="online",
                                file_type="text", content=content)
        db.add(doc)
        db.commit()
        db.refresh(doc)
        rag_service.index_document(db, doc)
        n += 1
    return n


def main():
    db = SessionLocal()
    try:
        print("生成医生头像 + 扩充数据...")
        print(f"  生成头像：{gen_avatars(db)} 张 → {AVATAR_DIR}")
        print(f"  新增病例：{add_cases(db)} 例")
        print(f"  新增知识文档：{add_knowledge(db)} 篇（已向量化）")
        print("\n=== 当前数据总量 ===")
        print(f"  医生 {db.query(Doctor).count()}（均已配头像）"
              f"｜病例库 {db.query(CaseLibrary).count()}"
              f"｜知识文档 {db.query(KnowledgeDocument).count()}")
        print("✅ 完成。重新打包前端后，医生头像即可显示。")
    finally:
        db.close()


if __name__ == "__main__":
    main()
