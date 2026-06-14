"""药品/耗材演示数据。可独立运行，也被 seed_demo 调用。"""
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.core.database import SessionLocal
import app.models  # noqa
from app.models import Medicine, StockLog


MEDICINES = [
    # 名称, 类别, 规格, 单位, 厂家, 单价, 库存, 预警线
    ("阿莫西林胶囊", "drug", "0.25g*24粒", "盒", "华北制药", 18.5, 200, 30),
    ("布洛芬缓释胶囊", "drug", "0.3g*20粒", "盒", "中美史克", 22.0, 150, 30),
    ("奥美拉唑肠溶胶囊", "drug", "20mg*14粒", "盒", "阿斯利康", 35.0, 80, 20),
    ("阿托伐他汀钙片", "drug", "20mg*7片", "盒", "辉瑞制药", 45.0, 120, 20),
    ("缬沙坦胶囊", "drug", "80mg*7粒", "盒", "诺华制药", 38.0, 60, 15),
    ("二甲双胍片", "drug", "0.5g*30片", "盒", "中美华东", 16.0, 180, 30),
    ("硝酸甘油片", "drug", "0.5mg*100片", "瓶", "北京益民", 12.0, 8, 10),   # 低库存
    ("氯雷他定片", "drug", "10mg*6片", "盒", "先灵葆雅", 19.5, 90, 20),
    ("一次性注射器", "consumable", "5ml", "支", "山东威高", 0.8, 5000, 500),
    ("医用N95口罩", "consumable", "独立装", "个", "3M", 3.5, 30, 100),  # 低库存
    ("一次性手套", "consumable", "M号", "副", "蓝帆医疗", 0.6, 3000, 300),
    ("医用纱布块", "consumable", "8cm*8cm", "包", "振德医疗", 2.0, 600, 100),
    ("电子血压计", "device", "上臂式", "台", "欧姆龙", 268.0, 15, 5),
    ("血糖仪", "device", "家用", "台", "罗氏", 198.0, 12, 5),
    ("听诊器", "device", "双头", "个", "鱼跃", 88.0, 25, 8),
]


def seed_medicines(db):
    created = 0
    for name, cat, spec, unit, manu, price, stock, warn in MEDICINES:
        if db.query(Medicine).filter(Medicine.name == name).first():
            continue
        med = Medicine(name=name, category=cat, spec=spec, unit=unit,
                       manufacturer=manu, price=price, stock=stock,
                       warn_threshold=warn, note="")
        db.add(med)
        db.flush()
        db.add(StockLog(medicine_id=med.id, medicine_name=med.name,
                        change_type="in", quantity=stock, stock_after=stock,
                        note="初始入库"))
        created += 1
    db.commit()
    return created


def main():
    db = SessionLocal()
    try:
        n = seed_medicines(db)
        print(f"✅ 新增药品/物品 {n} 项，当前共 {db.query(Medicine).count()} 项")
    finally:
        db.close()


if __name__ == "__main__":
    main()
