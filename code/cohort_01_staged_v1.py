# -*- coding: utf-8 -*-
import duckdb, json
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)

STROKE = """(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%'
          OR icd_code IN ('431','432','433','434','435','436','437','438')
          OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"""

steps = {}
# L0 sepsis3 基础
steps['0_sepsis3_rows'] = c.execute("select count(*) from mimiciv_derived.sepsis3").fetchone()[0]
steps['0_sepsis3_true'] = c.execute("select count(*) from mimiciv_derived.sepsis3 where sepsis3").fetchone()[0]
steps['0_sepsis3_true_stays'] = c.execute("select count(distinct stay_id) from mimiciv_derived.sepsis3 where sepsis3").fetchone()[0]

# L1 join icustay_detail
base = """
WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
     d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT * FROM s JOIN d USING (stay_id)
"""
steps['1_joined'] = c.execute("select count(*) from (" + base + ")").fetchone()[0]

# L2 age >= 18
q2 = "select count(*) from (" + base + ") where admission_age >= 18"
steps['2_age_ge18'] = c.execute(q2).fetchone()[0]

# L3 ICU LOS > 24h
q3 = "select count(*) from (" + base + ") where admission_age >= 18 and los_icu > 1"
steps['3_los_gt24h'] = c.execute(q3).fetchone()[0]

# L4 first ICU stay per hadm (hospital stay seq / icu seq)
q4 = "select count(*) from (" + base + ") where admission_age >= 18 and los_icu > 1 and first_hosp_stay"
steps['4_first_hosp_stay'] = c.execute(q4).fetchone()[0]

# L5 exclude malignancy (any malignant neoplasm ICD)
mal = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%' "
q5 = "select count(*) from (" + base + ") b where admission_age >= 18 and los_icu > 1 and first_hosp_stay and hadm_id NOT IN (" + mal + ")"
steps['5_excl_malignancy'] = c.execute(q5).fetchone()[0]

# L6 exclude COVID-19 (U071 etc.)
cov = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('U071','U0711','B342','B9729')"
q6 = "select count(*) from (" + base + ") b where admission_age >= 18 and los_icu > 1 and first_hosp_stay and hadm_id NOT IN (" + mal + ") and hadm_id NOT IN (" + cov + ")"
steps['6_excl_covid'] = c.execute(q6).fetchone()[0]

# L7 exclude stroke at admission (principal dx = stroke)
q7 = "select count(*) from (" + base + ") b where admission_age >= 18 and los_icu > 1 and first_hosp_stay and hadm_id NOT IN (" + mal + ") and hadm_id NOT IN (" + cov + ") and hadm_id NOT IN (SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + STROKE + ")"
steps['7_excl_principal_stroke'] = c.execute(q7).fetchone()[0]

print(json.dumps(steps, indent=1, ensure_ascii=False))
print("\n目标：20841  差：", 20841 - steps['7_excl_principal_stroke'])
c.close()
