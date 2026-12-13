# -*- coding: utf-8 -*-
"""修正循环性：合并症特征只用"既往住院"计算，不用本次住院的诊断码。"""
import duckdb, pandas as pd, warnings
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

BASE = r"."
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
df = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
ids = ",".join(str(int(x)) for x in df.hadm_id)

# 既往住院（admittime 更早）里的脑血管病与合并症
sql_prior = """
with cur as (select hadm_id, subject_id, admittime from mimiciv_hosp.admissions)
select d.hadm_id,
  max(case when (x.icd_code like 'I6%' or x.icd_code like '43%' or x.icd_code like 'G45%') then 1 else 0 end) as prior_cvd
from cur d
join cur p on p.subject_id = d.subject_id and p.admittime < d.admittime
join mimiciv_hosp.diagnoses_icd x on x.hadm_id = p.hadm_id
where d.hadm_id in (""" + ids + """)
group by d.hadm_id
"""
prior = c.execute(sql_prior).fetchdf()
m = df.merge(prior, on="hadm_id", how="left")
m["prior_cvd"] = m.prior_cvd.fillna(0).astype(int)
print("n=%d stroke=%d" % (len(m), m.cva.sum()))
print()
print("=== 仅用「既往住院」的脑血管病史 ===")
print(pd.crosstab(m.prior_cvd, m.cva, margins=True))
print()
print("既往住院有脑血管病者占比: %.1f%%" % (100*m.prior_cvd.mean()))
print("卒中组中既往有脑血管史: %.1f%%" % (100*m[m.cva==1].prior_cvd.mean()))
print("非卒中组中既往有脑血管史: %.1f%%" % (100*m[m.cva==0].prior_cvd.mean()))

F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
def test(cols, label):
    X = m[cols].astype(float); y = m.cva.astype(int)
    Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=42)
    p = Pipeline([("imp",SimpleImputer(strategy="median")),
                  ("clf",HistGradientBoostingClassifier(random_state=42,max_iter=300))]).fit(Xtr,ytr).predict_proba(Xte)[:,1]
    print("  %-40s AUROC=%.4f" % (label, roc_auc_score(yte,p)))

print()
print("=== 非循环特征下的可预测性 ===")
test(["prior_cvd"], "仅既往住院脑血管史")
test(F15, "仅 15 特征")
test(F15 + ["prior_cvd"], "15 特征 + 既往住院脑血管史")
c.close()
