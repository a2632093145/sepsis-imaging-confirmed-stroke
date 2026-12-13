# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/mimiciii/mimiciii"
for t in ["labs_first_day","gcs_first_day","weight_first_day","icustay_detail","abx_prescriptions_list","vasopressor_durations","sofa"]:
    try:
        cols = [r[0] for r in c.execute("describe select * from read_parquet('" + B + "/" + t + ".parquet') limit 1").fetchall()]
        n = c.execute("select count(*) from read_parquet('" + B + "/" + t + ".parquet')").fetchone()[0]
        print("===", t, "rows:", n)
        print("   ", cols[:22])
    except Exception as e:
        print("===", t, "ERR", str(e)[:120])
