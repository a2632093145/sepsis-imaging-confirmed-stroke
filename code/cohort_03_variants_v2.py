# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
STROKE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + STROKE
MAL_ALL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
MAL_SOLID = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE (icd_code LIKE 'C%' OR icd_code LIKE '1%') AND icd_code NOT LIKE 'C44%' AND icd_code NOT LIKE '173%'"

base = """WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT * FROM s JOIN d USING (stay_id)"""

def q(extra):
    return c.execute("select count(*) from (" + base + ") b where admission_age >= 18 " + extra).fetchone()[0]

first_icu = "SELECT hadm_id FROM mimiciv_derived.icustay_detail qualify row_number() over (partition by hadm_id order by icu_intime) = 1"
t = 20841
variants = {
 "G_first_icu_stay": "and los_icu > 1 and hadm_id in (" + first_icu + ") and hadm_id not in (" + MAL_ALL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")",
 "H_mal_solid_only": "and los_icu > 1 and first_hosp_stay and hadm_id not in (" + MAL_SOLID + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")",
 "I_first_icu_mal_solid": "and los_icu > 1 and hadm_id in (" + first_icu + ") and hadm_id not in (" + MAL_SOLID + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")",
 "J_no_covid_filter": "and los_icu > 1 and first_hosp_stay and hadm_id not in (" + MAL_ALL + ") and hadm_id not in (" + PRIN + ")",
 "K_no_mal_filter": "and los_icu > 1 and first_hosp_stay and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")",
}
for k, v in variants.items():
    try:
        n = q(v); print(f"  {k:22s} = {n:6d}   差 {n-t:+6d}")
    except Exception as e:
        print("  ", k, "ERR", str(e)[:120])
c.close()
