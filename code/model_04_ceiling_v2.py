# -*- coding: utf-8 -*-
"""天花板测试：加入更丰富的特征，看 AUROC 能到多少。"""
import duckdb, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

BASE = r"."
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")

# 扩展特征：SOFA、APSIII、Charlson、氧合、通气、更全的实验室
ext = c.execute("""
select d.stay_id, f.sofa as first_day_sofa, a.apsiii, ch.charlson_comorbidity_index,
       v.ventilation_status, lab.aniongap_max, lab.sodium_max, lab.potassium_max,
       lab.creatinine_max, lab.bun_max, lab.hemoglobin_min, lab.wbc_max, lab.platelets_min,
       lab.bilirubin_total_max, lab.inr_max, lab.ptt_max, bg.lactate_max, vit.meanbp_min
from mimiciv_derived.icustay_detail d
left join mimiciv_derived.first_day_sofa f on f.stay_id=d.stay_id
left join mimiciv_derived.apsiii a on a.stay_id=d.stay_id
left join mimiciv_derived.charlson ch on ch.hadm_id=d.hadm_id
left join mimiciv_derived.ventilation v on v.stay_id=d.stay_id
left join mimiciv_derived.first_day_lab lab on lab.stay_id=d.stay_id
left join mimiciv_derived.first_day_bg bg on bg.stay_id=d.stay_id
left join mimiciv_derived.first_day_vitalsign vit on vit.stay_id=d.stay_id
""").fetchdf()
# ventilation 多行，取首行去重
ext = ext.drop_duplicates(subset=["stay_id"])
ext["vent"] = ext["ventilation_status"].notna().astype(int)
ext = ext.drop(columns=["ventilation_status"])
dfx = base.merge(ext, on="stay_id", how="left")
print("扩展后列:", list(dfx.columns))
print("n=%d stroke=%d" % (len(dfx), dfx.cva.sum()))

feats_full = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc",
              "hf","htn","hld","pna","abx","vp",
              "first_day_sofa","apsiii","charlson_comorbidity_index","vent",
              "aniongap_max","sodium_max","potassium_max","creatinine_max","bun_max",
              "hemoglobin_min","wbc_max","platelets_min","bilirubin_total_max","inr_max","ptt_max","lactate_max","meanbp_min"]
feats_full = [f for f in feats_full if f in dfx.columns]
X = dfx[feats_full].astype(float); y = dfx.cva.astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=42)

for name, clf in [
  ("HistGB(扩展特征)", HistGradientBoostingClassifier(random_state=42, max_iter=300)),
  ("RF(扩展特征)", RandomForestClassifier(n_estimators=500, random_state=42, n_jobs=4, min_samples_leaf=20)),
]:
    pipe = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", clf)])
    pipe.fit(Xtr,ytr)
    p = pipe.predict_proba(Xte)[:,1]
    print(f"  {name:18s} test AUROC = {roc_auc_score(yte,p):.4f}")

# 单变量：SOFA/APSIII/Charlson 各自的 AUC
print()
print("=== 新增强候选单变量 AUC ===")
for f in ["first_day_sofa","apsiii","charlson_comorbidity_index","vent","creatinine_max","bun_max","meanbp_min"]:
    if f not in dfx: continue
    v = dfx[f].astype(float); m = v.notna()
    if m.sum()<100: continue
    print(f"  {f:26s} AUC={roc_auc_score(y[m], v[m]):.3f}  缺失={100*(~m).mean():4.1f}%")
c.close()