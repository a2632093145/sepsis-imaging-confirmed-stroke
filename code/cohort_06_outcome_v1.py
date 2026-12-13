# -*- coding: utf-8 -*-
import duckdb, json
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
STROKE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + STROKE
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
Z = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'Z8673'"

cohort_sql = """
WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT b.subject_id, b.hadm_id, b.stay_id, b.admission_age, b.los_icu, b.gender
FROM s JOIN d b USING (stay_id)
WHERE b.admission_age >= 18 AND b.los_icu >= 1 AND b.first_hosp_stay
  AND b.hadm_id NOT IN (""" + MAL + ") AND b.hadm_id NOT IN (" + COV + ") AND b.hadm_id NOT IN (" + PRIN + ") AND b.hadm_id NOT IN (" + Z + ")"
n = c.execute("select count(*) from (" + cohort_sql + ")").fetchone()[0]
print("队列:", n)

# 结局：次诊断位置出现卒中
out_sql = """
WITH coh AS (""" + cohort_sql + """)
SELECT count(*) AS n,
       sum(CASE WHEN d.hadm_id IS NOT NULL THEN 1 ELSE 0 END) AS stroke_n
FROM coh
LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num > 1 AND """ + STROKE + """) d
ON coh.hadm_id = d.hadm_id
"""
r = c.execute(out_sql).fetchone()
print("总例数:", r[0], "| 次诊断卒中:", r[1], "| 患病率: %.2f%%" % (100.0*r[1]/r[0]))
print("\n稿内对照: 训练 13.18% (1923/14588), 测试 13.75% (860/6253), 合计 %.2f%%" % (100*2783/20841))

# 若不过滤既往史（Z8673），看患病率
cohort_sql2 = cohort_sql.replace(" AND b.hadm_id NOT IN (" + Z + ")", "")
r2 = c.execute("""
WITH coh AS (""" + cohort_sql2 + """)
SELECT count(*), sum(CASE WHEN d.hadm_id IS NOT NULL THEN 1 ELSE 0 END)
FROM coh LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num > 1 AND """ + STROKE + """) d ON coh.hadm_id=d.hadm_id
""").fetchone()
print("不过滤 Z8673: n=%d, stroke=%d, %.2f%%" % (r2[0], r2[1], 100.0*r2[1]/r2[0]))

# 任何位置卒中
r3 = c.execute("""
WITH coh AS (""" + cohort_sql + """)
SELECT count(*), sum(CASE WHEN d.hadm_id IS NOT NULL THEN 1 ELSE 0 END)
FROM coh LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE """ + STROKE + """) d ON coh.hadm_id=d.hadm_id
""").fetchone()
print("任意位置卒中: n=%d, stroke=%d, %.2f%%" % (r3[0], r3[1], 100.0*r3[1]/r3[0]))
c.close()
