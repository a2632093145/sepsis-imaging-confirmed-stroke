# -*- coding: utf-8 -*-
import duckdb, pandas as pd
BASE = r"."
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
df = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
ids = ",".join(str(int(x)) for x in df.hadm_id)

# 我自己的"任何位置有脑血管 ICD"标志
sql = """select hadm_id, max(case when icd_code like 'I6%' or icd_code like '43%' or icd_code like 'G45%' then 1 else 0 end) as any_cvd
from mimiciv_hosp.diagnoses_icd where hadm_id in (""" + ids + """) group by hadm_id"""
mine = c.execute(sql).fetchdf()
ch = c.execute("select hadm_id, cerebrovascular_disease from mimiciv_derived.charlson where hadm_id in (" + ids + ")").fetchdf()
m = df[["hadm_id","cva"]].merge(mine, on="hadm_id", how="left").merge(ch, on="hadm_id", how="left")
print("交叉表：Charlson 脑血管病  vs  我算的任意位置脑血管ICD")
print(pd.crosstab(m.cerebrovascular_disease, m.any_cvd, margins=True))
print()
print("一致性: %.2f%%" % (100*(m.cerebrovascular_disease == m.any_cvd).mean()))
print()
print("结局 cva 与 any_cvd 的一致性: %.2f%%" % (100*(m.cva == m.any_cvd).mean()))
print(pd.crosstab(m.cva, m.any_cvd, margins=True))
c.close()
