# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/已加速-NWICU-SQL知识库/NWICU-SQL知识库/NWICU.duckdb", read_only=True)
targets = ["anion gap","sodium","potassium","lactate","ph","rbc","red blood cell"]
print("=== 精确匹配目标化验（Blood）===")
for t in targets:
    q = ("select itemid, label from d_labitems where lower(label) = '" + t + "' and lower(fluid)='blood'")
    rows = c.execute(q).fetchall()
    print("  ", t, "->", rows[:3])
print()
print("=== d_items 中神经系统相关 ===")
q2 = "select itemid, label from d_items where lower(label) similar to '.*(gcs|glasgow|coma|motor|verbal|eye).*' limit 15"
print(c.execute(q2).fetchdf().to_string())
print()
print("=== chartevents 中的神经项（按 label 出现量）===")
q3 = """select d.label, count(*) n from chartevents c join d_items d using(itemid)
where lower(d.label) similar to '.*(gcs|glasgow|coma).*' group by 1 order by n desc limit 10"""
print(c.execute(q3).fetchdf().to_string())
c.close()
