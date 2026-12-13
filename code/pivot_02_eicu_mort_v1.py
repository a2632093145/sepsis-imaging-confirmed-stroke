# -*- coding: utf-8 -*-
"""eICU 院内死亡可得性快查。"""
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
q = ("select hospitaldischargestatus, count(*) n from read_parquet('" + B + "/patient.parquet') "
     "group by 1 order by n desc")
print(c.execute(q).fetchdf().to_string())
q2 = ("select count(*) total, sum(case when hospitaldischargestatus='Expired' then 1 else 0 end) died "
      "from read_parquet('" + B + "/patient.parquet') where unitdischargeoffset >= 1440")
print(c.execute(q2).fetchdf().to_string())
