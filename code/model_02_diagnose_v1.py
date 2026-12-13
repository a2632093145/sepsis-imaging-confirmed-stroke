# -*- coding: utf-8 -*-
import numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE = r"."
FEATS = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
df = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
y = df.cva.astype(int)
print("n=%d  stroke=%d (%.2f%%)" % (len(df), y.sum(), 100*y.mean()))
print()
print("=== 单变量 AUROC（含方向）===")
for f in FEATS:
    v = df[f].astype(float)
    m = v.notna()
    if m.sum() < 100 or y[m].nunique() < 2: 
        print(f"  {f:12s} 缺测过多"); continue
    a = roc_auc_score(y[m], v[m])
    print(f"  {f:12s} AUC={a:.3f}  缺失={100*(~m).mean():5.1f}%  卒中均值={v[y==1].mean():8.2f}  非卒中={v[y==0].mean():8.2f}")

print()
print("=== 互斥性检查：卒中组各特征分布是否真的不同 ===")
for f in ["gcs","age","lactate","rbc","anion_gap"]:
    a = df.loc[y==1, f].describe(); b = df.loc[y==0, f].describe()
    print(f"  {f:10s} 卒中 mean={a['mean']:.2f} sd={a['std']:.2f} | 非卒中 mean={b['mean']:.2f} sd={b['std']:.2f}")

print()
X = df[FEATS].astype(float)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=42)
lr = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
               ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))])
lr.fit(Xtr, ytr)
p = lr.predict_proba(Xte)[:,1]
print("逻辑回归（无 SMOTE）测试 AUROC = %.4f" % roc_auc_score(yte, p))

# 仅年龄+性别基线
X2 = df[["age","male"]].astype(float)
X2tr,X2te,y2tr,y2te = train_test_split(X2, y, test_size=0.3, stratify=y, random_state=42)
lr2 = Pipeline([("imp", SimpleImputer(strategy="median")),("sc",StandardScaler()),("clf",LogisticRegression(max_iter=2000))])
lr2.fit(X2tr,y2tr)
print("仅年龄+性别 测试 AUROC = %.4f" % roc_auc_score(y2te, lr2.predict_proba(X2te)[:,1]))
