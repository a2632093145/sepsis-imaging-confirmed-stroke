# -*- coding: utf-8 -*-
"""外部验证：MIMIC-IV 训练 → eICU 直接应用（不改模型、不重训）。"""
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.utils import resample
import lightgbm as lgb, duckdb

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42

# --- MIMIC：重建影像结局 ---
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
pos = pd.read_parquet(BASE + "/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"] = pd.to_datetime(pos["charttime"])
c2 = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c2.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                 + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
c2.close()
tim["icu_intime"]=pd.to_datetime(tim["icu_intime"]); tim["icu_outtime"]=pd.to_datetime(tim["icu_outtime"])
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)]
base["cva_img"] = base.stay_id.isin(during.stay_id.unique()).astype(int)
print("MIMIC 结局: %d/%d = %.2f%%" % (base.cva_img.sum(), len(base), 100*base.cva_img.mean()))

X = base[F15].astype(float); y = base["cva_img"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
imp = SimpleImputer(strategy="median").fit(Xtr)
clf = lgb.LGBMClassifier(n_estimators=300, num_leaves=31, learning_rate=0.05, max_depth=-1,
                         random_state=SEED, n_jobs=4, verbose=-1).fit(imp.transform(Xtr), ytr)
p_int = clf.predict_proba(imp.transform(Xte))[:,1]
print("MIMIC 内部测试 AUROC = %.4f" % roc_auc_score(yte, p_int))

# --- eICU：直接应用 ---
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
Xe = e[F15].astype(float); ye = e["cva"].astype(int)
pe = clf.predict_proba(imp.transform(Xe))[:,1]
auc = roc_auc_score(ye, pe)
print("eICU 外部验证 AUROC = %.4f (n=%d, 阳性=%d)" % (auc, len(e), ye.sum()))

# bootstrap CI
rng = np.random.RandomState(SEED); boots=[]
for _ in range(500):
    idx = rng.randint(0, len(ye), len(ye))
    if ye.iloc[idx].nunique()<2: continue
    boots.append(roc_auc_score(ye.iloc[idx], pe[idx]))
lo, hi = np.percentile(boots,[2.5,97.5])
print("eICU AUROC 95%% CI = %.4f – %.4f" % (lo, hi))

# 特征分布漂移
print()
print("=== 关键变量分布对比（训练 vs eICU）===")
for f in ["age","gcs","lactate","hld","abx","vp","hf","htn"]:
    print("  %-10s MIMIC mean=%6.2f 缺失%4.1f%% | eICU mean=%6.2f 缺失%4.1f%%" %
          (f, X[f].mean(), 100*X[f].isna().mean(), Xe[f].mean(), 100*Xe[f].isna().mean()))

# 变体：去掉两个映射质量差的特征（abx 在 MIMIC 恒为 1；hld 在 eICU 只捕获 2%）
F13 = [f for f in F15 if f not in ("abx","hld")]
imp13 = SimpleImputer(strategy="median").fit(Xtr[F13])
clf2 = lgb.LGBMClassifier(n_estimators=300, num_leaves=31, learning_rate=0.05, max_depth=-1,
                          random_state=SEED, n_jobs=4, verbose=-1).fit(imp13.transform(Xtr[F13]), ytr)
p_int13 = clf2.predict_proba(imp13.transform(Xte[F13]))[:,1]
pe13 = clf2.predict_proba(imp13.transform(Xe[F13]))[:,1]
auc13 = roc_auc_score(ye, pe13)
print("13 特征（去 abx/hld）: MIMIC 内部 %.4f | eICU %.4f" % (roc_auc_score(yte,p_int13), auc13))
boots=[]
for _ in range(500):
    idx = rng.randint(0, len(ye), len(ye))
    if ye.iloc[idx].nunique()<2: continue
    boots.append(roc_auc_score(ye.iloc[idx], pe13[idx]))
lo13, hi13 = np.percentile(boots,[2.5,97.5])
print("13 特征 eICU 95%% CI = %.4f – %.4f" % (lo13, hi13))

json.dump({"mimic_auroc": float(roc_auc_score(yte,p_int)), "eicu_auroc": float(auc),
           "eicu_auroc_13feat": float(auc13), "eicu_ci_13feat": [float(lo13), float(hi13)],
           "eicu_ci": [float(lo), float(hi)], "n_mimic": int(len(base)), "n_eicu": int(len(e)),
           "prev_mimic": float(y.mean()), "prev_eicu": float(ye.mean())},
          open(BASE+"/results/05_external_eicu.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print()
print("已存 results/05_external_eicu.json")