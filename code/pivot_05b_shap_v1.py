# -*- coding: utf-8 -*-
"""SHAP 重要性（小样本，低内存）。"""
import os
os.environ["OMP_NUM_THREADS"]="1"; os.environ["OPENBLAS_NUM_THREADS"]="1"
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
import lightgbm as lgb

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
imp = SimpleImputer(strategy="median").fit(Xtr)
clf = lgb.LGBMClassifier(n_estimators=400, num_leaves=31, learning_rate=0.05, random_state=SEED, n_jobs=1, verbose=-1)
clf.fit(imp.transform(Xtr), ytr)

Xs = imp.transform(Xte.sample(800, random_state=SEED))
import shap
expl = shap.TreeExplainer(clf)
sv = expl.shap_values(Xs, check_additivity=False)
if isinstance(sv, list): sv = sv[1]
tab = pd.DataFrame({"feature":F15, "mean_abs_shap": np.abs(sv).mean(0)}).sort_values("mean_abs_shap", ascending=False)
tab["rank"] = range(1, len(tab)+1)
tab.to_csv(BASE+"/results/09_shap_importance.csv", index=False, encoding="utf-8-sig")
# 方向：SHAP 与特征值的相关符号
dirs = {}
for j,f in enumerate(F15):
    c = np.corrcoef(Xs[:,j], sv[:,j])[0,1]
    dirs[f] = "↑风险" if c > 0 else "↓风险"
tab["direction"] = tab.feature.map(dirs)
open(BASE+"/results/09_shap_table.md","w",encoding="utf-8").write(tab.to_markdown(index=False))
print(tab.head(12).to_string(index=False))
