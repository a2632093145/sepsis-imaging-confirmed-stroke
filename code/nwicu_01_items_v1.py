# -*- coding: utf-8 -*-
"""NWICU 探针：找 15 变量对应的 itemid。"""
import duckdb
c = duckdb.connect(r"data/已加速-NWICU-SQL知识库/NWICU-SQL知识库/NWICU.duckdb", read_only=True)
print("=== d_labitems 里的目标检验 ===")
q = """select itemid, label, fluid, category from d_labitems
where lower(label) similar to '.*(anion gap|sodium|potassium|lactate|ph|red blood cell|rbc|hemoglobin).*'"""
print(c.execute(q).fetchdf().to_string())
print()
print("=== d_items 里的 GCS ===")
q2 = "select itemid, label, linksto from d_items where lower(label) like '%gcs%' or lower(label) like '%glasgow%'"
print(c.execute(q2).fetchdf().head(15).to_string())
c.close()
