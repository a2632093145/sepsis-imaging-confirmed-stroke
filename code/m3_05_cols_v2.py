# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/mimiciii/mimiciii"
for t in ["labs_first_day","blood_gas_first_day"]:
    cols = [r[0] for r in c.execute("describe select * from read_parquet('" + B + "/" + t + ".parquet') limit 1").fetchall()]
    print("===", t)
    print("   ", cols)
    print()
print("=== prescriptions 抗生素 ===")
q = ("select count(distinct icustay_id) n from read_parquet('" + B + "/prescriptions.parquet') p "
     "where lower(drug) similar to '.*(vancomycin|piperacillin|cefepime|ceftriaxone|meropenem|levofloxacin|ciprofloxacin|metronidazole|ampicillin|azithromycin|clindamycin|linezolid|cefazolin|nafcillin|gentamicin|ertapenem|imipenem|doxycycline).*'")
print(c.execute(q).fetchone())
print([r[0] for r in c.execute("describe select * from read_parquet('" + B + "/prescriptions.parquet') limit 1").fetchall()])
