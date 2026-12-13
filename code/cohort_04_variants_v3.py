# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
STROKE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + STROKE
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
Z = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'Z8673'"
V = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'V1254'"

base = """WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT *, row_number() over (partition by hadm_id order by icu_intime) rn FROM mimiciv_derived.icustay_detail)
SELECT * FROM s JOIN d USING (stay_id)"""
def q(extra):
    return c.execute("select count(*) from (" + base + ") b where admission_age >= 18 " + extra).fetchone()[0]

t = 20841
common = " and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")"
tests = {
 "L_base_plus_Z8673":      "and los_icu > 1 and first_hosp_stay" + common + " and hadm_id not in (" + Z + ")",
 "M_base_plus_V1254":      "and los_icu > 1 and first_hosp_stay" + common + " and hadm_id not in (" + V + ")",
 "N_first_icu_in_hadm":    "and los_icu > 1 and rn = 1" + common,
 "O_first_icu_los_ge":     "and los_icu >= 1 and rn = 1" + common,
 "P_firsthosp_los_ge_z":   "and los_icu >= 1 and first_hosp_stay" + common + " and hadm_id not in (" + Z + ")",
}
for k, v in tests.items():
    try:
        n = q(v); print(f"  {k:24s} = {n:6d}   差 {n-t:+6d}")
    except Exception as e:
        print("  ", k, "ERR", str(e)[:150])
c.close()
