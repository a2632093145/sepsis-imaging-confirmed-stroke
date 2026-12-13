# -*- coding: utf-8 -*-
"""eICU 外部验证（院内死亡）：MIMIC 训练模型直接应用。"""
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
import lightgbm as lgb, duckdb

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"

# MIMIC 训练
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
imp = SimpleImputer(strategy="median").fit(Xtr)
clf = lgb.LGBMClassifier(n_estimators=400, num_leaves=31, learning_rate=0.05, max_depth=-1,
                         random_state=SEED, n_jobs=4, verbose=-1).fit(imp.transform(Xtr), ytr)
print("MIMIC 内部测试 AUROC = %.4f" % roc_auc_score(yte, clf.predict_proba(imp.transform(Xte))[:,1]))

# eICU
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
mort = c.execute("select patientunitstayid, hospitaldischargestatus from read_parquet('" + B + "/patient.parquet')").fetchdf()
e = e.merge(mort, on="patientunitstayid", how="left")
e["died"] = (e["hospitaldischargestatus"] == "Expired").astype(int)
e = e[e["hospitaldischargestatus"].notna()].copy()
print("eICU n=%d 死亡=%d (%.2f%%)" % (len(e), e.died.sum(), 100*e.died.mean()))
Xe = e[F15].astype(float); ye = e["died"].astype(int)
pe = clf.predict_proba(imp.transform(Xe))[:,1]
auc = roc_auc_score(ye, pe)
print("eICU 外部验证 AUROC = %.4f | AUPRC = %.4f | Brier = %.4f" %
      (auc, average_precision_score(ye, pe), brier_score_loss(ye, pe)))
rng = np.random.RandomState(SEED); boots=[]
for _ in range(500):
    idx = rng.randint(0,len(ye),len(ye))
    if ye.iloc[idx].nunique()<2: continue
    boots.append(roc_auc_score(ye.iloc[idx], pe[idx]))
lo,hi = np.percentile(boots,[2.5,97.5])
print("95%% CI = %.4f – %.4f" % (lo,hi))

print()
print("=== 分布对比（MIMIC 训练 vs eICU）===")
for f in F15:
    print("  %-10s MIMIC %6.2f (缺%4.1f%%) | eICU %6.2f (缺%4.1f%%)" %
          (f, X[f].mean(), 100*X[f].isna().mean(), Xe[f].mean(), 100*Xe[f].isna().mean()))
json.dump({"mimic": float(roc_auc_score(yte, clf.predict_proba(imp.transform(Xte))[:,1])),
           "eicu": float(auc), "ci":[float(lo),float(hi)], "n_eicu": int(len(e)), "deaths_eicu": int(ye.sum())},
          open(BASE+"/results/08_mortality_eicu.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print()
print("已存 results/08_mortality_eicu.json")
