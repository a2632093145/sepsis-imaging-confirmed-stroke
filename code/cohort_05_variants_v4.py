# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
STROKE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + STROKE
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
def inc(codes):
    lst = ",".join("'" + x + "'" for x in codes)
    return "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code IN (" + lst + ")"
base = """WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT * FROM s JOIN d USING (stay_id)"""
def q(extra):
    return c.execute("select count(*) from (" + base + ") b where admission_age >= 18 " + extra).fetchone()[0]
t = 20841
common = " and los_icu >= 1 and first_hosp_stay and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")"
tests = {
 "P_base(Z8673)":            inc(['Z8673']),
 "Q_+I693":                  inc(['Z8673','I693']),
 "R_+G459":                  inc(['Z8673','G459']),
 "S_+I693+G459":             inc(['Z8673','I693','G459']),
 "T_+I690_691_692":          inc(['Z8673','I693','I690','I691','I692']),
 "U_+all_I69":               inc(['Z8673','I693','I690','I691','I692','I698','I699']),
}
for k, excl in tests.items():
    n = q(common + " and hadm_id not in (" + excl + ")")
    print(f"  {k:22s} = {n:6d}   差 {n-t:+6d}")
c.close()
