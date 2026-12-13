# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
for t in ["mimiciv_derived.first_day_lab","mimiciv_derived.first_day_gcs","mimiciv_derived.first_day_weight","mimiciv_derived.charlson","mimiciv_derived.vasoactive_agent","mimiciv_derived.antibiotic"]:
    try:
        cols = [r[0] for r in c.execute("describe " + t).fetchall()]
        n = c.execute("select count(*) from " + t).fetchone()[0]
        print("===", t, "| rows:", n)
        print("   ", cols[:40])
    except Exception as e:
        print("===", t, "ERR", str(e)[:150])
c.close()
