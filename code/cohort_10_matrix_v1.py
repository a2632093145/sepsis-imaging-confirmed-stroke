# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
ACUTE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%' OR icd_code LIKE '432%' OR icd_code LIKE '430%')"
BROAD = "(icd_code LIKE '43%' OR icd_code LIKE 'I6%' OR icd_code LIKE 'G45%')"
HIST  = "icd_code IN ('Z8673','V1254','V171')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + ACUTE

def coh(excl_prin):
    p = " AND b.hadm_id NOT IN (" + PRIN + ")" if excl_prin else ""
    return """
WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT b.hadm_id FROM s JOIN d b USING (stay_id)
WHERE b.admission_age >= 18 AND b.los_icu >= 1 AND b.first_hosp_stay
  AND b.hadm_id NOT IN (""" + MAL + ") AND b.hadm_id NOT IN (" + COV + ")" + p

def preva(excl_prin, where, label):
    sql = ("WITH coh AS (" + coh(excl_prin) + ") SELECT count(*), sum(CASE WHEN o.hadm_id IS NOT NULL THEN 1 ELSE 0 END) "
           "FROM coh LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE " + where + ") o ON coh.hadm_id=o.hadm_id")
    n, k = c.execute(sql).fetchone()
    print(f"  {label:52s} {k:5d}/{n:6d} = {100.0*k/n:5.2f}%")

print("稿内 13.18%(训练)/13.75%(测试)/13.35%(合计)")
print()
preva(True,  "seq_num>1 AND " + ACUTE,        "排除主诊断卒中 + 急性卒中(次诊断)")
preva(False, "seq_num>1 AND " + ACUTE,        "不排除   + 急性卒中(次诊断)")
preva(True,  BROAD,                            "排除主诊断卒中 + 广义(任意位置)")
preva(False, BROAD,                            "不排除   + 广义(任意位置)")
preva(False, BROAD + " OR " + HIST,            "不排除   + 广义含既往史码")
preva(True,  BROAD + " OR " + HIST,            "排除主诊断卒中 + 广义含既往史码")
c.close()
