# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
b = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
print("=== eICU diagnosis 列 ===")
print([r[0] for r in c.execute("describe select * from read_parquet('" + b + "/diagnosis.parquet')").fetchall()])
print()
q = """select count(*) n, sum(case when diagnosisoffset is null then 1 else 0 end) null_off,
min(diagnosisoffset) mn, max(diagnosisoffset) mx,
sum(case when lower(diagnosisstring) like '%stroke%' then 1 else 0 end) stroke_rows
from read_parquet('""" + b + "/diagnosis.parquet')"
print(c.execute(q).fetchdf())
print()
q2 = """select diagnosisstring, count(*) n,
sum(case when diagnosisoffset >= 1440 then 1 else 0 end) after_24h,
sum(case when diagnosisoffset < 0 then 1 else 0 end) before_admit
from read_parquet('""" + b + "/diagnosis.parquet')
where lower(diagnosisstring) like '%stroke%'
group by 1 order by n desc limit 8"
print(c.execute(q2).fetchdf())
