# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/mimiciii/mimiciii"
print("=== d_labitems 目标项 ===")
q = ("select itemid, label, fluid from read_parquet('" + B + "/d_labitems.parquet') "
     "where lower(label) in ('anion gap','sodium','potassium','lactate','ph','red blood cells','rbc') "
     "and lower(fluid) in ('blood','whole blood')")
print(c.execute(q).fetchdf().to_string())
print()
print("=== d_items 里的 GCS 与体重 ===")
q2 = ("select itemid, label from read_parquet('" + B + "/d_items.parquet') "
      "where lower(label) like '%gcs%' or lower(label) like '%glasgow%' or lower(label) like '%admission weight%' or lower(label) like '%weight%' "
      "limit 20")
print(c.execute(q2).fetchdf().to_string())
print()
print("=== 表列 ===")
for t in ["icustays","patients","admissions","diagnoses_icd"]:
    print("  ", t, [r[0] for r in c.execute("describe select * from read_parquet('" + B + "/" + t + ".parquet') limit 1").fetchall()])
