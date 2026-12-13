# -*- coding: utf-8 -*-
"""拆解 Charlson：信号到底来自"既往卒中"这个循环变量，还是真有可预测性。"""
import duckdb, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

BASE = r"."
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
ch = c.execute("select hadm_id, cerebrovascular_disease, congestive_heart_failure, diabetes_without_cc,
                diabetes_with_cc, renal_disease, chronic_pulmonary_disease, myocardial_infarct,
                peripheral_vascular_disease, dementia, charlson_comorbidity_index
                from mimiciv_derived.charlson").fetchdf()
df = base.merge(ch, on="hadm_id", how="left")
print("n=%d" % len(df))

def test(cols, label):
    X = df[cols].astype(float); y = df.cva.astype(int)
    Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=42)
    p = Pipeline([("imp",SimpleImputer(strategy="median")),
                  ("clf",HistGradientBoostingClassifier(random_state=42,max_iter=300))]).fit(Xtr,ytr).predict_proba(Xte)[:,1]
    print(f"  {label:44s} n_feat={len(cols):2d}  AUROC={roc_auc_score(yte,p):.4f}")

F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
CVD = ["cerebrovascular_disease"]
CH_NOCVD = ["congestive_heart_failure","diabetes_without_cc","diabetes_with_cc","renal_disease",
            "chronic_pulmonary_disease","myocardial_infarct","peripheral_vascular_disease","dementia"]

print()
print("=== 循环性拆解 ===")
test(F15, "仅原 15 特征")
test(CVD, "仅 cerebrovascular_disease（=既往脑血管病）")
test(CVD + F15, "既往脑血管病 + 15 特征")
test(CH_NOCVD, "Charlson 除脑血管病外的其余 8 项")
test(CH_NOCVD + F15, "其余 8 项 + 15 特征")
test(["charlson_comorbidity_index"], "Charlson 总分（含脑血管病）")
test(CH_NOCVD + ["first_day_sofa","apsiii","vent","creatinine_max","bun_max","mbp_min"] + F15, "其余8项+SOFA/APSIII+15特征")

# 既往脑血管病的患病率对比
print()
print("=== 既往脑血管病标志 ===")
print(df.groupby("cva")["cerebrovascular_disease"].agg(["mean","sum","count"]))
c.close()
