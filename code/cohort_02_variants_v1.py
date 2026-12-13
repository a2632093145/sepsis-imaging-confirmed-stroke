# -*- coding: utf-8 -*-
import duckdb, json
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)

STROKE = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
HIST = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code IN ('Z8673','V1254')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + STROKE

base = """WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT * FROM s JOIN d USING (stay_id)"""

def q(extra):
    sql = "select count(*) from (" + base + ") b where admission_age >= 18 " + extra
    return c.execute(sql).fetchone()[0]

res = {}
# 变体 A：当前口径
res['A_base'] = q("and los_icu > 1 and first_hosp_stay and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")")
# 变体 B：LOS >= 24h（含正好24h）
res['B_los_ge'] = q("and los_icu >= 1 and first_hosp_stay and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")")
# 变体 C：去掉 first_hosp_stay
res['C_no_firststay'] = q("and los_icu > 1 and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")")
# 变体 D：加既往卒中史排除
res['D_plus_history'] = q("and los_icu > 1 and first_hosp_stay and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ") and hadm_id not in (" + HIST + ")")
# 变体 E：年龄>=18 且 age<90
res['E_age_lt90'] = q("and admission_age < 90 and los_icu > 1 and first_hosp_stay and hadm_id not in (" + MAL + ") and hadm_id not in (" + COV + ") and hadm_id not in (" + PRIN + ")")
# 变体 F：只取 SOFA>=2（separate check，sepsis3 已隐含）
res['F_sofa_ge2'] = c.execute("select count(*) from (select distinct stay_id from mimiciv_derived.sepsis3 where sepsis3 and sofa_score >= 2)").fetchone()[0]

target = 20841
for k, v in res.items():
    print(f"  {k:18s} = {v:6d}   差 {v-target:+6d}")
print("\n目标:", target)
c.close()
