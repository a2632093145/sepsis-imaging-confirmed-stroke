# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
print("schemas:", c.execute("select distinct table_schema from duckdb_tables()").fetchall())
for t in ["mimiciv_derived.sepsis3","mimiciv_derived.icustay_detail","mimiciv_derived.sofa","mimiciv_icu.icustays","mimiciv_hosp.diagnoses_icd"]:
    try:
        cols = [r[0]+":"+r[1] for r in c.execute("describe " + t).fetchall()]
        n = c.execute("select count(*) from " + t).fetchone()[0]
        print("===", t, "| rows:", n)
        print("  ", cols[:16])
    except Exception as e:
        print("===", t, "ERR", str(e)[:150])
c.close()
