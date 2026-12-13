# -*- coding: utf-8 -*-
"""确认：结局是否被"既往卒中"污染 —— 用主诊断史与既往住院史交叉验证。"""
import duckdb, pandas as pd, warnings
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

BASE = r"."
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")

sql = "select hadm_id, cerebrovascular_disease from mimiciv_derived.charlson"
cvd = c.execute(sql).fetchdf()
df = base.merge(cvd, on="hadm_id", how="left")

print("n=%d stroke=%d" % (len(df), df.cva.sum()))
print()
print("=== 既往脑血管病(cerebrovascular_disease) 与结局的交叉表 ===")
ct = pd.crosstab(df.cerebrovascular_disease, df.cva, margins=True)
print(ct)
print()

# 关键：在"没有既往脑血管病"的亚组里，模型还能预测吗？
sub = df[df.cerebrovascular_disease == 0].copy()
print("无既往脑血管病亚组: n=%d, stroke=%d (%.2f%%)" % (len(sub), sub.cva.sum(), 100*sub.cva.mean()))
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
if sub.cva.sum() >= 50:
    X = sub[F15].astype(float); y = sub.cva.astype(int)
    Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=42)
    p = Pipeline([("imp",SimpleImputer(strategy="median")),
                  ("clf",HistGradientBoostingClassifier(random_state=42,max_iter=300))]).fit(Xtr,ytr).predict_proba(Xte)[:,1]
    print("  该亚组内 15 特征 AUROC = %.4f" % roc_auc_score(yte,p))

# 另一亚组：有既往脑血管病
sub2 = df[df.cerebrovascular_disease == 1]
print("有既往脑血管病亚组: n=%d, stroke=%d (%.2f%%)" % (len(sub2), sub2.cva.sum(), 100*sub2.cva.mean()))

# 检查 stroke 里有多少同时有 cerebrovascular_disease
print()
print("卒中组中带既往脑血管病的比例: %.1f%%" % (100*df[df.cva==1].cerebrovascular_disease.mean()))
print("非卒中组中带既往脑血管病的比例: %.1f%%" % (100*df[df.cva==0].cerebrovascular_disease.mean()))
c.close()
