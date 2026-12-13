# -*- coding: utf-8 -*-
"""eICU 队列与时间锚定结局（先出计数，再谈变量映射）。"""
import duckdb, pandas as pd
BASE = r"."
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
D = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd_derived"

# 1) 年龄：字符串，含 '> 89'
age_sql = """
select patientunitstayid,
  case when age = '> 89' then 90 else try_cast(age as integer) end as age
from read_parquet('""" + B + """/patient.parquet')
"""

# 2) 脓毒症：admissiondx 或 diagnosis 含 sepsis
sepsis_sql = """
select distinct patientunitstayid from (
  select patientunitstayid from read_parquet('""" + B + """/admissiondx.parquet')
   where lower(admitdxpath) like '%sepsis%' or lower(admitdxpath) like '%septic%'
  union
  select patientunitstayid from read_parquet('""" + B + """/diagnosis.parquet')
   where lower(diagnosisstring) like '%sepsis%' or lower(diagnosisstring) like '%septic%'
)
"""

# 3) 入院卒中（排除用）：admissiondx 含卒中/颅内出血
poa_sql = """
select distinct patientunitstayid from read_parquet('""" + B + """/admissiondx.parquet')
where lower(admitdxpath) like '%cva%' or lower(admitdxpath) like '%stroke%'
   or lower(admitdxpath) like '%hemorrhage, intracranial%' or lower(admitdxpath) like '%hemorrhage/hematoma, intracranial%'
   or lower(admitdxpath) like '%subarachnoid%'
"""

# 4) 结局：diagnosis 含卒中且 diagnosisoffset >= 1440（入 ICU 24h 后）
out_sql = """
select distinct patientunitstayid from read_parquet('""" + B + """/diagnosis.parquet')
where (lower(diagnosisstring) like '%stroke%' or lower(diagnosisstring) like '%intracerebral%'
       or lower(diagnosisstring) like '%ischemic%' or lower(diagnosisstring) like '%hemorrhage, intracranial%'
       or lower(diagnosisstring) like '%subarachnoid hemorrhage%')
  and diagnosisoffset >= 1440
"""

q = """
with age as (""" + age_sql + """),
sep as (""" + sepsis_sql + """),
poa as (""" + poa_sql + """),
outc as (""" + out_sql + """),
stay as (
  select patientunitstayid, unitdischargeoffset from read_parquet('""" + B + """/patient.parquet')
)
select
  (select count(*) from age where age >= 18) n_age18,
  (select count(*) from sep) n_sepsis,
  (select count(*) from age a join sep s using(patientunitstayid) where a.age >= 18) n_sepsis_age18,
  (select count(*) from age a join sep s using(patientunitstayid) join stay st using(patientunitstayid)
    where a.age >= 18 and st.unitdischargeoffset >= 1440) n_los_ge24h,
  (select count(*) from age a join sep s using(patientunitstayid) join stay st using(patientunitstayid)
    where a.age >= 18 and st.unitdischargeoffset >= 1440 and a.patientunitstayid not in (select patientunitstayid from poa)) n_excl_poa_stroke,
  (select count(*) from outc) n_outcome_all,
  (select count(*) from age a join sep s using(patientunitstayid) join stay st using(patientunitstayid)
    where a.age >= 18 and st.unitdischargeoffset >= 1440 and a.patientunitstayid not in (select patientunitstayid from poa)
      and a.patientunitstayid in (select patientunitstayid from outc)) n_outcome_in_cohort
"""
print(c.execute(q).fetchdf().T)
