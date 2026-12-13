# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
ACUTE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%' OR icd_code LIKE '432%' OR icd_code LIKE '430%')"
BROAD9_10 = "(icd_code LIKE '43%' OR icd_code LIKE '438%' OR icd_code LIKE 'I6%' OR icd_code LIKE 'G45%')"
BROAD_NOSEQ = "(icd_code LIKE '43%' OR icd_code LIKE 'I6%' OR icd_code LIKE 'G45%')"
Z = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'Z8673'"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + ACUTE
coh = """
WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT b.subject_id, b.hadm_id, b.stay_id FROM s JOIN d b USING (stay_id)
WHERE b.admission_age >= 18 AND b.los_icu >= 1 AND b.first_hosp_stay
  AND b.hadm_id NOT IN (""" + MAL + ") AND b.hadm_id NOT IN (" + COV + ") AND b.hadm_id NOT IN (" + PRIN + ")"
def cnt(where, label):
    sql = ("WITH coh AS (" + coh + ") SELECT count(*), sum(CASE WHEN o.hadm_id IS NOT NULL THEN 1 ELSE 0 END) "
           "FROM coh LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE " + where + ") o ON coh.hadm_id=o.hadm_id")
    n, k = c.execute(sql).fetchone()
    print(f"  {label:44s} {k:5d}/{n} = {100.0*k/n:5.2f}%")
print("稿内: 13.18% / 13.75%，合计 13.35%")
print()
cnt("seq_num > 1 AND " + ACUTE,      "急性卒中(ICD9 430-432/433/434/436 + ICD10 I61-I64)，次诊断")
cnt(ACUTE,                          "急性卒中，任意诊断位置")
cnt("seq_num > 1 AND " + BROAD_NOSEQ, "广义(全部43*/I6*/G45，含TIA与后遗症)，次诊断")
cnt(BROAD_NOSEQ,                    "广义，任意位置")
cnt("seq_num > 1 AND " + BROAD9_10,   "广义 43%/438%/I6%/G45%，次诊断")
c.close()
