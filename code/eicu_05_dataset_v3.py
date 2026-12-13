# -*- coding: utf-8 -*-
"""eICU 数据集构建：队列 25,179，15 变量映射（首 24h），时间锚定结局。"""
import duckdb, pandas as pd
BASE = r"."
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
D = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd_derived"

sql = """
with pat as (
  select patientunitstayid, gender, admissionweight, unitdischargeoffset,
         case when age = '> 89' then 90 else try_cast(age as integer) end as age
  from read_parquet('""" + B + """/patient.parquet')
),
sep as (
  select distinct patientunitstayid from (
    select patientunitstayid from read_parquet('""" + B + """/admissiondx.parquet')
      where lower(admitdxpath) like '%sepsis%' or lower(admitdxpath) like '%septic%'
    union
    select patientunitstayid from read_parquet('""" + B + """/diagnosis.parquet')
      where lower(diagnosisstring) like '%sepsis%' or lower(diagnosisstring) like '%septic%')
),
poa as (
  select distinct patientunitstayid from read_parquet('""" + B + """/admissiondx.parquet')
  where lower(admitdxpath) like '%cva%' or lower(admitdxpath) like '%stroke%'
     or lower(admitdxpath) like '%intracranial%' or lower(admitdxpath) like '%subarachnoid%'
),
outc as (
  select distinct patientunitstayid from read_parquet('""" + B + """/diagnosis.parquet')
  where (lower(diagnosisstring) like '%stroke%' or lower(diagnosisstring) like '%intracerebral%'
         or lower(diagnosisstring) like '%ischemic%' or lower(diagnosisstring) like '%subarachnoid hemorrhage%')
    and diagnosisoffset >= 1440
),
coh as (
  select p.* from pat p join sep s using(patientunitstayid)
  where p.age >= 18 and p.unitdischargeoffset >= 1440
    and p.patientunitstayid not in (select patientunitstayid from poa)
),
lab as (
  select patientunitstayid,
    min(case when lower(labname)='anion gap' then labresult end) as anion_gap,
    min(case when lower(labname)='sodium' then labresult end) as sodium,
    min(case when lower(labname)='potassium' then labresult end) as potassium,
    min(case when lower(labname)='lactate' then labresult end) as lactate,
    min(case when lower(labname)='ph' then labresult end) as ph,
    min(case when lower(labname)='rbc' then labresult end) as rbc
  from read_parquet('""" + B + """/lab.parquet')
  where labresultoffset between 0 and 1440 and labresult is not null
  group by patientunitstayid
),
gcs as (
  select patientunitstayid, min(gcs) as gcs
  from read_parquet('""" + D + """/pivoted_gcs.parquet')
  where chartoffset between 0 and 1440 and gcs is not null group by 1
),
vp as (
  select distinct patientunitstayid from read_parquet('""" + D + """/pivoted_treatment_vasopressor.parquet')
  where chartoffset between 0 and 1440 and vasopressor is not null
),
abx as (
  select distinct patientunitstayid from read_parquet('""" + B + """/medication.parquet')
  where lower(drugname) similar to '.*(vancomycin|piperacillin|cefepime|ceftriaxone|meropenem|levofloxacin|ciprofloxacin|metronidazole|ampicillin|azithromycin|clindamycin|linezolid|daptomycin|cefazolin|cefuroxime|oxacillin|nafcillin|gentamicin|tobramycin|amikacin|ertapenem|imipenem|doxycycline|tigecycline|colistin|sulfamethoxazole|ancef).*'
    and drugstartoffset between 0 and 1440
),
past_hx as (
  select patientunitstayid,
    max(case when lower(pasthistoryvalue) like '%hypertension%' then 1 else 0 end) as htn,
    max(case when lower(pasthistoryvalue) like '%hyperlipid%' then 1 else 0 end) as hld,
    max(case when lower(pasthistoryvalue) like '%heart failure%' or lower(pasthistoryvalue) like '%chf%' then 1 else 0 end) as hf
  from read_parquet('""" + B + """/pasthistory.parquet') group by 1
),
dx as (
  select patientunitstayid,
    max(case when lower(diagnosisstring) like '%pneumonia%' then 1 else 0 end) as pna,
    max(case when lower(diagnosisstring) like '%heart failure%' then 1 else 0 end) as hf_dx,
    max(case when lower(diagnosisstring) like '%hyperlipid%' then 1 else 0 end) as hld_dx
  from read_parquet('""" + B + """/diagnosis.parquet') group by 1
)
select coh.patientunitstayid, coh.age, coh.gender, coh.admissionweight as weight,
       lab.anion_gap, lab.sodium, lab.potassium, lab.lactate, lab.ph, lab.rbc,
       gcs.gcs,
       coalesce(past_hx.htn,0) as htn,
       coalesce(greatest(past_hx.hld, dx.hld_dx),0) as hld,
       coalesce(greatest(past_hx.hf, dx.hf_dx),0) as hf,
       coalesce(dx.pna,0) as pna,
       case when abx.patientunitstayid is not null then 1 else 0 end as abx,
       case when vp.patientunitstayid is not null then 1 else 0 end as vp,
       case when outc.patientunitstayid is not null then 1 else 0 end as cva
from coh
left join lab using(patientunitstayid)
left join gcs using(patientunitstayid)
left join vp using(patientunitstayid)
left join abx using(patientunitstayid)
left join past_hx using(patientunitstayid)
left join dx using(patientunitstayid)
left join outc using(patientunitstayid)
"""
df = c.execute(sql).fetchdf()
print("eICU 队列:", len(df), "| 卒中:", int(df.cva.sum()), "(%.2f%%)" % (100*df.cva.mean()))
print()
print("缺失率:")
for f in ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]:
    print("   %-10s %5.1f%%   均值=%s" % (f, 100*df[f].isna().mean(), round(float(df[f].mean()),2) if df[f].notna().any() else "NA"))
df.to_parquet(BASE + "/data/analysis_eicu_v2.parquet", index=False)
print()
print("已存 analysis_eicu_v2.parquet")