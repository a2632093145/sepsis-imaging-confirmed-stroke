# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
for t in ["sepsis3","icustay_detail","icustays","patients","admissions"]:
    print("===", t)
    print("  ", [r[0]+":"+r[1] for r in c.execute("describe " + t).fetchall()][:14])
print()
print("sepsis3 行数:", c.execute("select count(*) from sepsis3").fetchone()[0])
print("sepsis3 stay 数:", c.execute("select count(distinct stay_id) from sepsis3").fetchone()[0])
print("icustay_detail 行:", c.execute("select count(*) from icustay_detail").fetchone()[0])
print("icustays 行:", c.execute("select count(*) from icustays").fetchone()[0])
print()
print("icustay_detail 样例:", c.execute("select * from icustay_detail limit 2").fetchall())
c.close()
