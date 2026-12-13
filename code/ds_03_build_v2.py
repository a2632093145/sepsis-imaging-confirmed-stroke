# -*- coding: utf-8 -*-
import duckdb, os, importlib
c = duckdb.connect(r"<LOCAL_PATH>", read_only=True)

OUT = r"<LOCAL_PATH>"

SQL = """
WITH coh AS (
  SELECT b.subject_id, b.hadm_id, b.stay_id, b.admission_age, b.gender, b.los_icu,
         CAST(b.icu_intime AS TIMESTAMP) AS icu_intime
  FROM (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3) s
  JOIN mimiciv_derived.icustay_detail b USING (stay_id)
  WHERE b.admission_age >= 18 AND b.los_icu >= 1 AND b.first_hosp_stay
    AND b.hadm_id NOT IN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%')
    AND b.hadm_id NOT IN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729'))
    AND b.hadm_id NOT IN (SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND
        (icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%'
         OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%'
         OR icd_code LIKE '432%' OR icd_code LIKE '430%'))
    AND b.hadm_id NOT IN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'Z8673')
),
outc AS (
  SELECT DISTINCT hadm_id, 1 AS cva
  FROM mimiciv_hosp.diagnoses_icd
  WHERE seq_num > 1 AND (
     icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%'
     OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%'
     OR icd_code LIKE '432%' OR icd_code LIKE '430%')
),
rbc24 AS (
  SELECT i.stay_id, min(c.rbc) AS rbc_min
  FROM mimiciv_icu.icustays i
  JOIN mimiciv_derived.complete_blood_count c ON c.hadm_id = i.hadm_id
  WHERE c.charttime >= i.intime AND c.charttime <= i.intime + INTERVAL 1 DAY AND c.rbc IS NOT NULL
  GROUP BY i.stay_id
),
como AS (
  SELECT hadm_id,
    max(CASE WHEN icd_code LIKE 'I50%' OR icd_code LIKE '428%' THEN 1 ELSE 0 END) AS hf,
    max(CASE WHEN icd_code LIKE 'I1%' OR icd_code LIKE '40%' THEN 1 ELSE 0 END) AS htn,
    max(CASE WHEN icd_code LIKE 'E78%' OR icd_code LIKE '272%' THEN 1 ELSE 0 END) AS hld,
    max(CASE WHEN icd_code LIKE 'J12%' OR icd_code LIKE 'J13%' OR icd_code LIKE 'J14%' OR icd_code LIKE 'J15%'
              OR icd_code LIKE 'J16%' OR icd_code LIKE 'J17%' OR icd_code LIKE 'J18%'
              OR icd_code LIKE '48%' OR icd_code LIKE '486%' THEN 1 ELSE 0 END) AS pna
  FROM mimiciv_hosp.diagnoses_icd GROUP BY hadm_id
)
SELECT coh.subject_id, coh.hadm_id, coh.stay_id,
  coh.admission_age AS age,
  CASE WHEN coh.gender = 'M' THEN 1 ELSE 0 END AS male,
  w.weight_admit AS weight,
  g.gcs_min AS gcs,
  lab.aniongap_min AS anion_gap,
  lab.sodium_min AS sodium,
  lab.potassium_min AS potassium,
  bg.lactate_min AS lactate,
  bga.ph_min AS ph,
  rbc24.rbc_min AS rbc,
  COALESCE(como.hf,0) AS hf, COALESCE(como.htn,0) AS htn,
  COALESCE(como.hld,0) AS hld, COALESCE(como.pna,0) AS pna,
  CASE WHEN ab.stay_id IS NOT NULL THEN 1 ELSE 0 END AS abx,
  CASE WHEN va.stay_id IS NOT NULL THEN 1 ELSE 0 END AS vp,
  COALESCE(outc.cva, 0) AS cva
FROM coh
LEFT JOIN mimiciv_derived.first_day_weight w USING (stay_id)
LEFT JOIN mimiciv_derived.first_day_gcs g USING (stay_id)
LEFT JOIN mimiciv_derived.first_day_lab lab USING (stay_id)
LEFT JOIN mimiciv_derived.first_day_bg bg USING (stay_id)
LEFT JOIN mimiciv_derived.first_day_bg_art bga USING (stay_id)
LEFT JOIN rbc24 USING (stay_id)
LEFT JOIN como USING (hadm_id)
LEFT JOIN (SELECT DISTINCT stay_id FROM mimiciv_derived.antibiotic) ab USING (stay_id)
LEFT JOIN (SELECT DISTINCT stay_id FROM mimiciv_derived.vasoactive_agent) va USING (stay_id)
LEFT JOIN outc USING (hadm_id)
"""

c.execute("COPY (" + SQL + ") TO '" + OUT + "' (FORMAT PARQUET)")
n = c.execute("select count(*) from read_parquet('" + OUT + "')").fetchone()[0]
k = c.execute("select sum(cva) from read_parquet('" + OUT + "')").fetchone()[0]
print("数据集:", n, "| 卒中:", k, "| 患病率: %.2f%%" % (100.0*k/n))
print("缺失率:")
for r in c.execute("""select column_name,
  round(100.0*sum(case when val is null then 1 else 0 end)/count(*),2) from (
  select unnest(['age','weight','gcs','anion_gap','sodium','potassium','lactate','ph','rbc']) as column_name,
         unnest([age,weight,gcs,anion_gap,sodium,potassium,lactate,ph,rbc]) as val from read_parquet('""" + OUT + """'))
  group by 1 order by 2 desc""").fetchall():
    print("   ", r[0], str(r[1]) + "%")
c.close()

print()
for pkg in ["sklearn","lightgbm","xgboost","catboost","imblearn","pandas","numpy","matplotlib"]:
    try:
        importlib.import_module(pkg); print("  OK", pkg)
    except Exception as e:
        print("  MISSING", pkg)
