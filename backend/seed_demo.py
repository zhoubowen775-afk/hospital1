"""扩充演示数据：在 init_db.py 基础上追加更多医生、病人、预约、病历、病例、知识库。

用法：
    python seed_demo.py

可重复运行：已存在的账号/数据会自动跳过，不会重复插入。
"""
import sys
from datetime import datetime, timedelta

# Windows 控制台 UTF-8 输出
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.core.database import SessionLocal
from app.core.security import hash_password
import app.models  # noqa: F401
from app.models import (
    Appointment, CaseLibrary, Department, Doctor, DoctorAdvice,
    DoctorArticle, Insurance, KnowledgeDocument, MedicalRecord, Patient,
    TreatmentRecord, User,
)
from app.services import rag_service


def get_or_create_user(db, username, role, real_name, phone="", password="123456"):
    u = db.query(User).filter(User.username == username).first()
    if u:
        return u, False
    u = User(username=username, password_hash=hash_password(password),
             role=role, real_name=real_name, phone=phone)
    db.add(u)
    db.flush()
    return u, True


def ensure_departments(db):
    names = ["内科", "外科", "儿科", "妇产科", "骨科", "神经内科",
             "心血管内科", "呼吸内科", "消化内科", "皮肤科", "眼科",
             "耳鼻喉科", "口腔科", "急诊科", "肿瘤科"]
    result = {}
    for name in names:
        d = db.query(Department).filter(Department.name == name).first()
        if not d:
            d = Department(name=name, description=f"{name}诊疗服务")
            db.add(d)
            db.flush()
        result[name] = d
    db.commit()
    return result


def seed_doctors(db, depts):
    """更多医生。username 形如 doctor6, doctor7 ...（避免与已有 doctor1-5 冲突）。"""
    doctors_data = [
        # 姓名, 科室, 性别, 职称, 学历, 擅长, 荣誉, 是否优秀
        ("孙丽华", "心血管内科", "女", "主任医师", "博士", "冠心病、心律失常、心力衰竭介入治疗", "省级名医、心血管学会理事", 1),
        ("周建国", "呼吸内科", "男", "主任医师", "博士", "慢阻肺、哮喘、肺部感染、呼吸衰竭", "市级科技进步奖", 1),
        ("吴秀英", "消化内科", "女", "副主任医师", "硕士", "胃炎、消化道溃疡、肝胆疾病、胃肠镜", "优秀医师", 0),
        ("郑海峰", "神经内科", "男", "主任医师", "博士", "脑卒中、帕金森、癫痫、头痛眩晕", "省卫生系统先进个人", 1),
        ("冯晓梅", "皮肤科", "女", "主治医师", "硕士", "湿疹、痤疮、银屑病、皮肤过敏", "", 0),
        ("蒋文博", "眼科", "男", "副主任医师", "硕士", "白内障、青光眼、近视矫正手术", "市青年医学骨干", 0),
        ("韩雪", "妇产科", "女", "主任医师", "博士", "高危妊娠、妇科肿瘤、不孕不育", "省妇幼保健先进个人", 1),
        ("许志强", "骨科", "男", "主任医师", "博士", "脊柱外科、关节置换、运动损伤", "市级劳动模范", 1),
        ("曹敏华", "儿科", "女", "副主任医师", "硕士", "新生儿疾病、小儿哮喘、儿童营养", "优秀儿科医师", 0),
        ("邓伟", "急诊科", "男", "副主任医师", "硕士", "急危重症抢救、创伤急救、中毒处理", "急救先进工作者", 0),
        ("彭丽", "肿瘤科", "女", "主任医师", "博士", "肺癌、乳腺癌、化疗及靶向治疗", "省抗癌协会委员", 1),
        ("董建华", "耳鼻喉科", "男", "主治医师", "硕士", "鼻炎、咽喉炎、中耳炎、扁桃体手术", "", 0),
    ]
    created = 0
    for i, (name, dept, gender, title, edu, spec, honor, feat) in enumerate(doctors_data, start=6):
        username = f"doctor{i}"
        u, is_new = get_or_create_user(db, username, "doctor", name)
        if db.query(Doctor).filter(Doctor.user_id == u.id).first():
            continue
        doc = Doctor(
            user_id=u.id, department_id=depts[dept].id, name=name, gender=gender,
            title=title, education=edu, specialty=spec, honor=honor,
            intro=f"{name}，{title}，{edu}学历，长期从事{dept}临床工作，擅长{spec}。",
            is_featured=feat,
        )
        db.add(doc)
        created += 1
    db.commit()
    return created


def seed_patients(db):
    """更多病人，username 形如 patient4, patient5 ...（已有 patient1-3）。"""
    patients_data = [
        ("刘德华", "男", "13800138004", "示例市朝阳区幸福路1号", "青霉素过敏"),
        ("张曼玉", "女", "13800138005", "示例市海淀区学院路2号", "无"),
        ("陈奕迅", "男", "13800138006", "示例市西城区长安街3号", "海鲜过敏"),
        ("王菲", "女", "13800138007", "示例市东城区前门大街4号", "无"),
        ("梁朝伟", "男", "13800138008", "示例市丰台区南三环5号", "磺胺类药物过敏"),
        ("林青霞", "女", "13800138009", "示例市石景山区八角路6号", "无"),
        ("周润发", "男", "13800138010", "示例市通州区运河大街7号", "无"),
        ("巩俐", "女", "13800138011", "示例市昌平区回龙观8号", "花粉过敏"),
    ]
    created = 0
    insurance_types = ["城镇职工医保", "城乡居民医保", "新农合"]
    for i, (name, gender, phone, addr, allergy) in enumerate(patients_data, start=4):
        username = f"patient{i}"
        u, is_new = get_or_create_user(db, username, "patient", name, phone)
        p = db.query(Patient).filter(Patient.user_id == u.id).first()
        if p:
            continue
        p = Patient(user_id=u.id, name=name, gender=gender, phone=phone,
                    address=addr, allergy=allergy,
                    id_card=f"1101011990010{i:04d}")
        db.add(p)
        db.flush()
        # 医保
        itype = insurance_types[i % 3]
        ratio = {"城镇职工医保": 0.8, "城乡居民医保": 0.7, "新农合": 0.6}[itype]
        total = 1000.0 * (i % 5 + 1)
        db.add(Insurance(
            patient_id=p.id, insurance_type=itype, reimburse_ratio=ratio,
            total_amount=total, reimbursed_amount=round(total * ratio, 2),
            records=f'[{{"date":"2026-0{i%9+1}-15","item":"门诊","amount":{round(total*ratio,2)}}}]',
        ))
        created += 1
    db.commit()
    return created


def seed_appointments_and_records(db):
    """为部分病人生成预约 + 病历 + 治疗记录 + 医嘱。"""
    doctors = db.query(Doctor).all()
    patients = db.query(Patient).all()
    if not doctors or not patients:
        return 0, 0

    # 若已有较多预约则跳过，避免重复堆积
    if db.query(Appointment).count() >= 10:
        return 0, 0

    now = datetime.now()
    scenarios = [
        ("反复咳嗽两周，伴低热", "呼吸内科", "急性支气管炎",
         "胸片示支气管纹理增粗，无肺炎征象", "用药后症状缓解",
         "阿莫西林克拉维酸钾 + 止咳化痰", "", "多休息、多饮水",
         "注意保暖，避免受凉，按时服药，一周后复诊"),
        ("胸闷气短，活动后加重", "心血管内科", "冠心病、心绞痛",
         "心电图示ST段压低，建议冠脉造影", "症状有所控制",
         "阿司匹林 + 阿托伐他汀 + 单硝酸异山梨酯", "", "心脏康复训练",
         "低盐低脂饮食，戒烟限酒，随身携带硝酸甘油"),
        ("上腹隐痛，餐后明显，反酸", "消化内科", "慢性胃炎、胃溃疡",
         "胃镜示胃窦多发糜烂，HP阳性", "规范治疗中",
         "奥美拉唑 + 阿莫西林 + 克拉霉素（四联根除HP）", "", "规律饮食",
         "忌辛辣刺激，规律进餐，疗程结束后复查HP"),
        ("头晕、肢体麻木、言语不清", "神经内科", "短暂性脑缺血发作",
         "头颅MRI未见明显梗死灶，颈动脉超声示斑块", "病情稳定",
         "阿司匹林 + 氯吡格雷 + 他汀类", "", "肢体功能锻炼",
         "控制血压血脂，警惕卒中复发，定期神经科随访"),
        ("膝关节疼痛，上下楼明显", "骨科", "膝关节骨性关节炎",
         "X线示关节间隙变窄、骨赘形成", "保守治疗中",
         "硫酸氨基葡萄糖 + 双氯芬酸钠", "必要时关节腔注射", "股四头肌锻炼",
         "控制体重，避免剧烈运动和长时间下蹲"),
        ("皮肤瘙痒、红斑反复发作", "皮肤科", "慢性湿疹",
         "皮肤镜检查符合湿疹表现", "症状反复",
         "氯雷他定 + 外用糖皮质激素软膏", "", "皮肤保湿护理",
         "避免搔抓和热水烫洗，远离过敏原，加强保湿"),
    ]

    appt_count = rec_count = 0
    dept_by_name = {d.name: d for d in db.query(Department).all()}
    for i, (cause, dept_name, diag, condition, recovery,
            drug, surgery, rehab, advice) in enumerate(scenarios):
        patient = patients[i % len(patients)]
        # 找该科室的医生
        dept = dept_by_name.get(dept_name)
        doctor = next((d for d in doctors if d.department_id == (dept.id if dept else None)), doctors[i % len(doctors)])

        # 已完成的历史预约
        appt = Appointment(
            patient_id=patient.id, doctor_id=doctor.id,
            department_id=doctor.department_id, patient_name=patient.name,
            cause=cause, appoint_time=now - timedelta(days=i + 1),
            advice=advice, status="done",
        )
        db.add(appt)
        db.flush()
        appt_count += 1

        rec = MedicalRecord(
            patient_id=patient.id, doctor_id=doctor.id, appointment_id=appt.id,
            condition=condition, diagnosis=diag, recovery=recovery,
        )
        db.add(rec)
        db.flush()
        db.add(TreatmentRecord(record_id=rec.id, drug_plan=drug,
                               surgery_plan=surgery, rehab_plan=rehab))
        db.add(DoctorAdvice(record_id=rec.id, doctor_id=doctor.id, content=advice))
        rec_count += 1

        # 再来一个未来的待就诊预约
        if i < 4:
            db.add(Appointment(
                patient_id=patients[(i + 2) % len(patients)].id, doctor_id=doctor.id,
                department_id=doctor.department_id,
                patient_name=patients[(i + 2) % len(patients)].name,
                cause=cause, appoint_time=now + timedelta(days=i + 1, hours=3),
                status="pending",
            ))
            appt_count += 1
    db.commit()
    return appt_count, rec_count


def seed_cases(db):
    """更多病例库（相似病例检索用）。"""
    cases = [
        ("冠心病不稳定型心绞痛", "冠心病", "胸闷胸痛、活动后加重、含服硝酸甘油可缓解",
         "不稳定型心绞痛", "抗血小板+他汀+硝酸酯类，必要时PCI", "症状控制，未发生心梗"),
        ("慢性阻塞性肺疾病急性加重", "慢阻肺", "咳嗽咳痰加重、气促、活动耐力下降",
         "COPD急性加重期", "支气管扩张剂+糖皮质激素+抗感染+氧疗", "肺功能改善，顺利出院"),
        ("急性脑梗死", "脑梗死", "突发一侧肢体无力、口角歪斜、言语含糊",
         "急性缺血性脑卒中", "溶栓治疗+抗血小板+康复训练", "肢体功能部分恢复"),
        ("乳腺癌早期", "乳腺癌", "无痛性乳房肿块、质硬、边界不清",
         "乳腺浸润性导管癌I期", "保乳手术+术后化疗+内分泌治疗", "术后恢复良好，定期随访"),
        ("2型糖尿病合并酮症", "糖尿病", "多饮多尿、乏力、恶心、血糖显著升高",
         "2型糖尿病酮症", "补液+胰岛素+纠正电解质紊乱", "血糖血酮恢复正常"),
        ("急性阑尾炎穿孔", "阑尾炎", "转移性右下腹痛、高热、腹膜刺激征阳性",
         "急性化脓性阑尾炎伴穿孔", "急诊腹腔镜阑尾切除+腹腔冲洗", "术后恢复顺利"),
        ("小儿手足口病", "手足口病", "发热、手足口腔疱疹、食欲下降",
         "手足口病（普通型）", "对症退热+口腔护理+隔离观察", "一周内痊愈"),
        ("过敏性鼻炎", "过敏性鼻炎", "阵发性喷嚏、清水样鼻涕、鼻塞鼻痒",
         "常年性变应性鼻炎", "鼻用糖皮质激素+抗组胺药+避免过敏原", "症状明显缓解"),
        ("甲状腺功能亢进", "甲亢", "心悸、消瘦、易怒、突眼、甲状腺肿大",
         "Graves病", "抗甲状腺药物（甲巯咪唑）+定期监测甲功", "甲功逐步恢复正常"),
        ("腰椎间盘突出症", "腰椎间盘突出", "腰痛伴下肢放射痛、麻木、活动受限",
         "L4-L5椎间盘突出", "卧床休息+理疗+营养神经，必要时手术", "疼痛缓解，功能改善"),
    ]
    created = 0
    for title, dis, sym, diag, treat, out in cases:
        if db.query(CaseLibrary).filter(CaseLibrary.title == title).first():
            continue
        db.add(CaseLibrary(title=title, disease=dis, symptoms=sym,
                           diagnosis=diag, treatment=treat, outcome=out))
        created += 1
    db.commit()
    return created


def seed_knowledge(db):
    """更多知识库文档（会向量化，供 AI 问诊/检索引用）。"""
    docs = [
        ("冠心病诊疗指南", "medical",
         "冠状动脉粥样硬化性心脏病（冠心病）是冠状动脉血管发生粥样硬化导致血管腔狭窄或阻塞、引起心肌缺血缺氧或坏死的心脏病。\n\n"
         "典型症状：发作性胸骨后压榨样疼痛，可放射至左肩、左臂，多在体力活动或情绪激动时诱发，休息或含服硝酸甘油后缓解。\n\n"
         "治疗原则：1）改善生活方式，戒烟限酒、低盐低脂饮食、适度运动；2）药物治疗，抗血小板药（阿司匹林）、他汀类调脂、β受体阻滞剂、硝酸酯类；3）必要时行冠脉介入治疗（PCI）或冠脉搭桥手术。"),
        ("脑卒中防治知识", "medical",
         "脑卒中（中风）分为缺血性和出血性两大类，是我国成人致死、致残的首位病因。\n\n"
         "快速识别口诀“FAST”：F（Face）面部不对称、口角歪斜；A（Arm）手臂无力抬不起；S（Speech）言语不清；T（Time）一旦出现立即拨打120。\n\n"
         "急性缺血性卒中在发病4.5小时内可考虑静脉溶栓治疗，时间就是大脑。预防关键在于控制高血压、糖尿病、高血脂，戒烟，房颤患者需抗凝。"),
        ("糖尿病饮食与管理", "medical",
         "糖尿病是一组以高血糖为特征的代谢性疾病。2型糖尿病占绝大多数。\n\n"
         "饮食管理原则：控制总热量，定时定量进餐；主食粗细搭配，多选低升糖指数食物；限制精制糖和饱和脂肪；保证优质蛋白和膳食纤维摄入。\n\n"
         "血糖监测：定期监测空腹和餐后血糖、糖化血红蛋白（建议控制在7%以下）。规律运动有助于改善胰岛素敏感性。务必遵医嘱用药，预防低血糖。"),
        ("高血压患者生活方式干预", "medical",
         "高血压是最常见的慢性病之一，也是心脑血管疾病最主要的危险因素。\n\n"
         "生活方式干预（贯穿治疗始终）：1）限制钠盐，每日<5克；2）控制体重，BMI<24；3）规律有氧运动，每周至少150分钟；4）戒烟限酒；5）心理平衡，保证睡眠。\n\n"
         "家庭血压监测建议早晚各测一次，长期记录。多数患者需长期甚至终身服药，切勿自行停药。"),
        ("儿童发热家庭护理", "medical",
         "发热是儿童最常见的症状之一，多由病毒或细菌感染引起。\n\n"
         "家庭护理：体温<38.5℃以物理降温为主（温水擦浴、减少衣物、多饮水）；≥38.5℃可在医生指导下使用对乙酰氨基酚或布洛芬退热。\n\n"
         "警惕信号：精神萎靡、持续高热不退、抽搐、呼吸困难、皮疹、3月龄以下婴儿发热，应立即就医。不建议交替或盲目使用多种退热药。"),
        ("医保门诊慢特病报销政策", "insurance",
         "门诊慢特病是指需要长期门诊治疗、费用较高的慢性病和特殊疾病，如高血压、糖尿病、冠心病、恶性肿瘤门诊放化疗、尿毒症透析等。\n\n"
         "参保人确诊后可向医保经办机构申请慢特病备案，备案通过后门诊相关费用可按规定比例报销，通常设有年度限额。\n\n"
         "报销比例因病种和医院级别而异，城镇职工一般高于城乡居民。具体病种目录、起付线和限额以当地医保政策为准。"),
        ("住院医保报销流程", "insurance",
         "住院医保报销基本流程：1）入院时持医保卡办理登记；2）住院期间费用实时结算或出院时结算；3）医保统筹基金按比例支付，个人承担起付线及自付部分。\n\n"
         "报销比例（参考）：一级医院约80%-90%，二级医院约70%-80%，三级医院约60%-70%。起付线随医院级别提高。\n\n"
         "异地就医需提前办理备案，否则报销比例可能降低。乙类药品和部分诊疗项目需先自付一定比例再纳入报销。"),
        ("合理用药与药物安全", "medical",
         "合理用药是指安全、有效、经济地使用药物。\n\n"
         "用药原则：遵医嘱按时按量服药，不随意增减剂量或停药；注意药物相互作用，多种药物同服前应咨询医生或药师；抗生素须凭处方使用，不可滥用。\n\n"
         "特殊人群（孕妇、儿童、老人、肝肾功能不全者）用药需格外谨慎。出现皮疹、呼吸困难等过敏反应应立即停药就医。妥善保存药品，注意有效期。"),
    ]
    created = 0
    for title, cat, content in docs:
        if db.query(KnowledgeDocument).filter(KnowledgeDocument.title == title).first():
            continue
        doc = KnowledgeDocument(title=title, category=cat, source_type="online",
                                file_type="text", content=content)
        db.add(doc)
        db.commit()
        db.refresh(doc)
        rag_service.index_document(db, doc)
        created += 1
    return created


def seed_articles(db):
    """为部分医生添加已发布的作品（同步进知识库）。"""
    if db.query(DoctorArticle).count() > 0:
        return 0
    doctors = db.query(Doctor).limit(3).all()
    if not doctors:
        return 0
    articles = [
        ("浅谈冠心病的早期识别与预防", "article",
         "冠心病早期常表现为劳累后胸闷、气短，容易被忽视。本文从危险因素、典型症状、检查手段和日常预防四个方面，帮助大众建立对冠心病的科学认识……"),
        ("一例慢性胃炎合并HP感染的诊疗体会", "case",
         "患者男性，45岁，反复上腹隐痛三月。胃镜示胃窦糜烂，HP阳性。采用四联疗法根除HP，配合饮食调整，疗程结束后复查HP转阴，症状消失。本病例提示规范根除HP的重要性……"),
        ("社区高血压管理的实践与思考", "paper",
         "目的：探讨社区高血压规范化管理模式的效果。方法：对辖区300例高血压患者进行分级管理、随访干预。结果：规范管理组血压控制率显著提高。结论：社区分级管理有助于提升高血压防控水平……"),
    ]
    created = 0
    for i, (title, atype, content) in enumerate(articles):
        doc_art = DoctorArticle(
            doctor_id=doctors[i % len(doctors)].id, title=title,
            article_type=atype, content=content, status="published",
        )
        db.add(doc_art)
        db.commit()
        db.refresh(doc_art)
        # 同步进知识库
        kdoc = KnowledgeDocument(
            title=title, category="doctor", source_type="online",
            file_type="article", content=content,
        )
        db.add(kdoc)
        db.commit()
        db.refresh(kdoc)
        rag_service.index_document(db, kdoc)
        doc_art.synced = 1
        db.commit()
        created += 1
    return created


def main():
    db = SessionLocal()
    try:
        print("开始扩充演示数据...")
        depts = ensure_departments(db)
        print(f"  科室就绪：{len(depts)} 个")
        print(f"  新增医生：{seed_doctors(db, depts)} 名")
        print(f"  新增病人：{seed_patients(db)} 名")
        a, r = seed_appointments_and_records(db)
        print(f"  新增预约：{a} 条，病历：{r} 份")
        print(f"  新增病例库：{seed_cases(db)} 例")
        print(f"  新增知识文档：{seed_knowledge(db)} 篇（已向量化）")
        print(f"  新增医生作品：{seed_articles(db)} 篇（已同步知识库）")

        print("\n=== 当前数据总量 ===")
        print(f"  科室 {db.query(Department).count()}｜医生 {db.query(Doctor).count()}"
              f"｜病人 {db.query(Patient).count()}｜预约 {db.query(Appointment).count()}")
        print(f"  病历 {db.query(MedicalRecord).count()}｜病例库 {db.query(CaseLibrary).count()}"
              f"｜知识文档 {db.query(KnowledgeDocument).count()}")
        print("\n✅ 演示数据扩充完成！")
        print("   新增医生账号：doctor6 ~ doctor17，密码 123456")
        print("   新增病人账号：patient4 ~ patient11，密码 123456")
    finally:
        db.close()


if __name__ == "__main__":
    main()
