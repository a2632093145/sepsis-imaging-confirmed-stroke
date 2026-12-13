# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
D = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd_derived"
print("=== pivoted_bg 列 ===")
print([r[0] for r in c.execute("describe select * from read_parquet('" + D + "/pivoted_bg.parquet') limit 1").fetchall()])
print()
print("=== lab 里与卒中相关的项目名 ===")
q = ("select labname, count(*) n from read_parquet('" + B + "/lab.parquet') "
     "where lower(labname) in ('ph','rbc','anion gap','sodium','potassium','lactate','chloride','bicarbonate') "
     "group by 1 order by n desc")
print(c.execute(q).fetchdf())
print()
print("=== pasthistory 里的心血管病史 ===")
q2 = ("select pasthistoryvalue, count(*) n from read_parquet('" + B + "/pasthistory.parquet') "
      "where lower(pasthistoryvalue) like '%hyperten%' or lower(pasthistoryvalue) like '%hyperlipid%' "
      "or lower(pasthistoryvalue) like '%heart failure%' group by 1 order by n desc limit 10")
print(c.execute(q2).fetchdf())
print()
print("=== treatment 里抗生素 ===")
q3 = ("select count(distinct patientunitstayid) n from read_parquet('" + B + "/treatment.parquet') "
      "where lower(treatmentstring) like '%antibiotic%' or lower(treatmentstring) like '%antimicrobial%'")
print(c.execute(q3).fetchdf())
