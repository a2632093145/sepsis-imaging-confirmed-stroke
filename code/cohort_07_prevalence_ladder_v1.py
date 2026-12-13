# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
S_STRICT = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
S_BROAD  = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE 'I65%' OR icd_code LIKE 'I66%' OR icd_code LIKE 'I67%' OR icd_code LIKE 'I69%' OR icd_code LIKE 'G45%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%' OR icd_code LIKE '435%' OR icd_code LIKE '438%')"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
PRIN_STRICT = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + S_STRICT
Z = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'Z8673'"

def cohort(excl_hist=True):
    extra = " AND b.hadm_id NOT IN (" + Z + ")" if excl_hist else ""
    return """
WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT b.subject_id, b.hadm_id, b.stay_id
FROM s JOIN d b USING (stay_id)
WHERE b.admission_age >= 18 AND b.los_icu >= 1 AND b.first_hosp_stay
  AND b.hadm_id NOT IN (""" + MAL + ") AND b.hadm_id NOT IN (" + COV + ") AND b.hadm_id NOT IN (" + PRIN_STRICT + ")" + extra

def prev(coh, outc, label):
    sql = "WITH coh AS (" + coh + ") SELECT count(*), sum(CASE WHEN o.hadm_id IS NOT NULL THEN 1 ELSE 0 END) FROM coh LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE " + outc + ") o ON coh.hadm_id=o.hadm_id"
    n, k = c.execute(sql).fetchone()
    print(f"  {label:46s} n={n:6d}  stroke={k:5d}  {100.0*k/n:5.2f}%")

print("稿内对照: 训练 13.18% (1923/14588) | 测试 13.75% (860/6253) | 合计 13.35%")
print()
prev(cohort(True),  "seq_num > 1 AND " + S_STRICT, "D1 严格：次诊断 + 排既往史")
prev(cohort(False), "seq_num > 1 AND " + S_STRICT, "D2 次诊断 + 不排既往史")
prev(cohort(False), S_STRICT,                      "D3 任意位置 + 不排既往史")
prev(cohort(False), S_BROAD,                       "D4 广义(含TIA/后遗症) + 任意位置")
prev(cohort(True),  S_BROAD,                       "D5 广义 + 排既往史")
c.close()
