# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
MAL = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'C%' OR icd_code LIKE '1%'"
COV = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code LIKE 'U07%' OR icd_code IN ('B342','B9729')"
S_STRICT = "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE '434%' OR icd_code LIKE '433%' OR icd_code LIKE '436%' OR icd_code LIKE '431%')"
PRIN = "SELECT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE seq_num = 1 AND " + S_STRICT
Z = "SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE icd_code = 'Z8673'"

# 队列：不含结局过滤（便于观察不同结局口径下的分母）
coh = """
WITH s AS (SELECT DISTINCT stay_id FROM mimiciv_derived.sepsis3 WHERE sepsis3),
 d AS (SELECT * FROM mimiciv_derived.icustay_detail)
SELECT b.subject_id, b.hadm_id, b.stay_id FROM s JOIN d b USING (stay_id)
WHERE b.admission_age >= 18 AND b.los_icu >= 1 AND b.first_hosp_stay
  AND b.hadm_id NOT IN (""" + MAL + ") AND b.hadm_id NOT IN (" + COV + ") AND b.hadm_id NOT IN (" + PRIN + ") AND b.hadm_id NOT IN (" + Z + ")"

# 看这一队列里，卒中 ICD 出现在哪些码上（按频次）
print("队列 n =", c.execute("select count(*) from (" + coh + ")").fetchone()[0])
print()
print("=== 该队列里出现的卒中/脑血管 ICD 及频次（Top 25）===")
q = ("WITH coh AS (" + coh + ") "
     "SELECT d.icd_code, d.icd_version, count(*) n FROM coh JOIN mimiciv_hosp.diagnoses_icd d USING (hadm_id) "
     "WHERE (d.icd_code LIKE 'I6%' OR d.icd_code LIKE 'G45%' OR d.icd_code LIKE '43%' OR d.icd_code LIKE 'I65%' OR d.icd_code LIKE 'I66%' OR d.icd_code LIKE 'I67%' OR d.icd_code LIKE 'I69%') "
     "GROUP BY 1,2 ORDER BY n DESC LIMIT 25")
for r in c.execute(q).fetchall(): print("  ", r)

print()
print("=== 若把「任何 I6*/G45*」「仅 I63I61I62I64」「含 I69 后遗症」分别算结局 ===")
def cnt(where):
    sql = ("WITH coh AS (" + coh + ") SELECT count(*), sum(CASE WHEN o.hadm_id IS NOT NULL THEN 1 ELSE 0 END) "
           "FROM coh LEFT JOIN (SELECT DISTINCT hadm_id FROM mimiciv_hosp.diagnoses_icd WHERE " + where + ") o ON coh.hadm_id=o.hadm_id")
    return c.execute(sql).fetchone()
for label, w in [
    ("I63/I61/I62/I64 (缺血+出血+其他)", "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%')"),
    ("+ G45 (TIA)", "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE 'G45%')"),
    ("+ I69 (后遗症)", "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE 'I69%')"),
    ("+ I65/I66/I67 (狭窄闭塞)", "(icd_code LIKE 'I63%' OR icd_code LIKE 'I61%' OR icd_code LIKE 'I62%' OR icd_code LIKE 'I64%' OR icd_code LIKE 'I65%' OR icd_code LIKE 'I66%' OR icd_code LIKE 'I67%')"),
    ("全部 I6* + G45", "(icd_code LIKE 'I6%' OR icd_code LIKE 'G45%')"),
]:
    n, k = cnt(w); print(f"  {label:38s} {k:5d}/{n} = {100.0*k/n:5.2f}%")
c.close()
