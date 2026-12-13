# -*- coding: utf-8 -*-
"""改结局：院内死亡。先看信号强度够不够撑一篇临床刊稿。"""
import duckdb, pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
import lightgbm as lgb

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
ids = ",".join(str(int(x)) for x in base.hadm_id.unique())
mort = c.execute("select hadm_id, hospital_expire_flag from mimiciv_hosp.admissions where hadm_id in (" + ids + ")").fetchdf()
c.close()
df = base.merge(mort, on="hadm_id", how="left")
print("队列:", len(df), "| 院内死亡:", int(df.hospital_expire_flag.sum()),
      "(%.2f%%)" % (100*df.hospital_expire_flag.mean()))
print("缺失:", int(df.hospital_expire_flag.isna().sum()))

X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
imp = SimpleImputer(strategy="median").fit(Xtr)

lr = LogisticRegression(max_iter=2000, class_weight="balanced").fit(imp.transform(Xtr), ytr)
print("逻辑回归 AUROC = %.4f" % roc_auc_score(yte, lr.predict_proba(imp.transform(Xte))[:,1]))

gbm = lgb.LGBMClassifier(n_estimators=400, num_leaves=31, learning_rate=0.05, random_state=SEED, n_jobs=4, verbose=-1)
gbm.fit(imp.transform(Xtr), ytr)
p = gbm.predict_proba(imp.transform(Xte))[:,1]
print("LightGBM AUROC = %.4f | AUPRC = %.4f" % (roc_auc_score(yte,p), average_precision_score(yte,p)))

# 单变量最强的几个
print()
print("=== 单变量 AUROC ===")
for f in F15 + ["gcs"]:
    if f not in df: continue
    v = df[f].astype(float); m = v.notna()
    a = roc_auc_score(y[m], v[m])
    print("  %-10s %.3f (缺失 %.1f%%)" % (f, a, 100*(~m).mean()))

# 加 SOFA 看天花板
c2 = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
sofa = c2.execute("select stay_id, sofa from mimiciv_derived.first_day_sofa where stay_id in ("
                  + ",".join(str(int(x)) for x in df.stay_id.unique()) + ")").fetchdf()
c2.close()
df2 = df.merge(sofa, on="stay_id", how="left")
X2 = df2[F15 + ["sofa"]].astype(float)
Xtr2,Xte2,ytr2,yte2 = train_test_split(X2, df2["hospital_expire_flag"].astype(int), test_size=0.3, stratify=df2["hospital_expire_flag"].astype(int), random_state=SEED)
imp2 = SimpleImputer(strategy="median").fit(Xtr2)
g2 = lgb.LGBMClassifier(n_estimators=400, num_leaves=31, learning_rate=0.05, random_state=SEED, n_jobs=4, verbose=-1).fit(imp2.transform(Xtr2), ytr2)
print()
print("15 特征 + SOFA AUROC = %.4f" % roc_auc_score(yte2, g2.predict_proba(imp2.transform(Xte2))[:,1]))
df[["stay_id","hadm_id","hospital_expire_flag"]].to_parquet(BASE + "/data/outcome_mortality.parquet", index=False)
