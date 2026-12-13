# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
b = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd"
for t in ["patient","pivoted_lab","pivoted_gcs","pivoted_treatment_vasopressor","pasthistory","treatment","apachepatientresult"]:
    for sub in [b + "/eicu_crd/", b + "/eicu_crd_derived/"]:
        import os
        p = sub + t + ".parquet"
        if os.path.exists(p):
            cols = [r[0] for r in c.execute("describe select * from read_parquet('" + p + "') limit 1").fetchall()]
            print("===", t, "->", sub.split("/")[-2])
            print("   ", cols[:22])
            break
