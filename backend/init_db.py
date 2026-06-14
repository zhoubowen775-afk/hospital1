"""初始化数据库：建表 + 写入种子数据。

用法：
    python init_db.py            # 建表并插入种子（已存在则跳过）
    python init_db.py --reset    # 删除所有表后重建（危险，会清空数据）
"""
import sys
from datetime import datetime, timedelta

# Windows 控制台默认 GBK，统一切到 UTF-8 以正常输出中文/符号
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
import app.models  # noqa: F401
from app.models import (
    Appointment, CaseLibrary, Department, Doctor, Insurance,
    KnowledgeDocument, Patient, User,
)
from app.services import rag_service


def ensure_database():
    """确保目标数据库存在（仅 MySQL 需要；连不上库名时自动 CREATE DATABASE）。"""
    if settings.db_driver == "sqlite":
        return
    from sqlalchemy import create_engine
    server_url = (
        f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
        f"@{settings.db_host}:{settings.db_port}/?charset=utf8mb4"
    )
    eng = create_engine(server_url)
    with eng.connect() as conn:
        conn.execute(text(
            f"CREATE DATABASE IF NOT EXISTS `{settings.db_name}` "
            "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        ))
        conn.commit()
    eng.dispose()


def seed(db):
    if db.query(User).filter(User.username == "admin").first():
        print("种子数据已存在，跳过。")
        return

    # 管理员
    db.add(User(username="admin", password_hash=hash_password("admin123"),
                role="admin", real_name="系统管理员"))

    # 科室
    dept_names = ["内科", "外科", "儿科", "妇产科", "骨科", "神经内科"]
    depts = {}
    for name in dept_names:
        d = Department(name=name, description=f"{name}诊疗服务")
        db.add(d)
        db.flush()
        depts[name] = d

    # 医生
    doctors_data = [
        ("张伟", "内科", "主任医师", "博士", "高血压、糖尿病、心血管疾病", 1),
        ("李静", "儿科", "副主任医师", "硕士", "小儿呼吸道感染、儿童保健", 1),
        ("王强", "外科", "主任医师", "博士", "普外科、微创手术", 1),
        ("赵敏", "妇产科", "副主任医师", "硕士", "孕期保健、妇科常见病", 0),
        ("陈涛", "骨科", "主治医师", "硕士", "骨折、关节疾病", 0),
    ]
    doctors = []
    for i, (name, dept, title, edu, spec, feat) in enumerate(doctors_data, 1):
        u = User(username=f"doctor{i}", password_hash=hash_password("123456"),
                 role="doctor", real_name=name)
        db.add(u)
        db.flush()
        doc = Doctor(user_id=u.id, department_id=depts[dept].id, name=name,
                     gender="男" if i % 2 else "女", title=title, education=edu,
                     specialty=spec, honor="市级先进工作者" if feat else "",
                     intro=f"{name}，{title}，擅长{spec}。", is_featured=feat)
        db.add(doc)
        db.flush()
        doctors.append(doc)

    # 病人
    patients = []
    for i in range(1, 4):
        u = User(username=f"patient{i}", password_hash=hash_password("123456"),
                 role="patient", real_name=f"病人{i}")
        db.add(u)
        db.flush()
        p = Patient(user_id=u.id, name=f"病人{i}", gender="男" if i % 2 else "女",
                    phone=f"1380000000{i}", address="示例市示例区")
        db.add(p)
        db.flush()
        patients.append(p)
        db.add(Insurance(patient_id=p.id, insurance_type="城镇职工医保",
                         reimburse_ratio=0.7, total_amount=1000.0,
                         reimbursed_amount=700.0,
                         records='[{"date":"2026-05-01","amount":700}]'))

    # 预约
    now = datetime.now()
    db.add(Appointment(patient_id=patients[0].id, doctor_id=doctors[0].id,
                       department_id=doctors[0].department_id,
                       patient_name=patients[0].name, cause="持续头痛三天",
                       appoint_time=now + timedelta(hours=2), status="pending"))
    db.add(Appointment(patient_id=patients[1].id, doctor_id=doctors[1].id,
                       department_id=doctors[1].department_id,
                       patient_name=patients[1].name, cause="小儿发烧咳嗽",
                       appoint_time=now + timedelta(days=1), status="pending"))

    # 病例库（相似病例检索用）
    cases = [
        ("高血压典型病例", "高血压", "头晕、头痛、血压升高至160/100",
         "原发性高血压", "缬沙坦+生活方式干预", "血压控制良好"),
        ("2型糖尿病病例", "糖尿病", "多饮多尿、体重下降、血糖偏高",
         "2型糖尿病", "二甲双胍+饮食控制", "血糖逐步稳定"),
        ("小儿上呼吸道感染", "上呼吸道感染", "发热、咳嗽、流涕",
         "急性上呼吸道感染", "对症处理+多饮水", "一周内康复"),
        ("急性阑尾炎", "阑尾炎", "右下腹疼痛、发热、恶心",
         "急性阑尾炎", "腹腔镜阑尾切除术", "术后恢复良好"),
    ]
    for title, dis, sym, diag, treat, out in cases:
        db.add(CaseLibrary(title=title, disease=dis, symptoms=sym,
                           diagnosis=diag, treatment=treat, outcome=out))

    db.commit()

    # 知识库示例文档（写入并向量化）
    knowledge = [
        ("高血压诊疗规范", "medical",
         "高血压是以体循环动脉血压增高为主要特征的临床综合征。\n\n"
         "诊断标准：非同日三次测量收缩压≥140mmHg和/或舒张压≥90mmHg。\n\n"
         "治疗原则：生活方式干预贯穿始终，包括限盐、控制体重、戒烟限酒、规律运动；"
         "药物治疗常用钙拮抗剂、ACEI/ARB、利尿剂等。"),
        ("糖尿病用药指南", "medical",
         "2型糖尿病的一线用药为二甲双胍。\n\n"
         "若血糖控制不佳，可联合磺脲类、DPP-4抑制剂、SGLT-2抑制剂或GLP-1受体激动剂。\n\n"
         "需定期监测血糖与糖化血红蛋白，并注意预防低血糖。"),
        ("城乡居民基本医疗保险报销政策", "insurance",
         "城乡居民医保住院报销比例一般为一级医院80%、二级医院70%、三级医院60%。\n\n"
         "起付线根据医院级别不同设置，门诊慢特病可按规定纳入报销范围。"),
    ]
    for title, cat, content in knowledge:
        doc = KnowledgeDocument(title=title, category=cat, source_type="online",
                                file_type="text", content=content)
        db.add(doc)
        db.commit()
        db.refresh(doc)
        rag_service.index_document(db, doc)

    print("✅ 种子数据写入完成。")
    print("   管理员: admin / admin123")
    print("   医生:   doctor1 ~ doctor5 / 123456")
    print("   病人:   patient1 ~ patient3 / 123456")


def main():
    reset = "--reset" in sys.argv
    print(f"连接数据库：{settings.db_host}:{settings.db_port}/{settings.db_name}")
    ensure_database()
    if reset:
        print("⚠️  --reset：删除所有表并重建")
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("✅ 表结构已就绪")

    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
