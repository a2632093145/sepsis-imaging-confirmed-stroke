# -*- coding: utf-8 -*-
"""南华 155 例验证：MIMIC 影像结局模型 → 南华人工标注。"""
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score
import lightgbm as lgb, duckdb

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42

# MIMIC 影像结局
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
pos = pd.read_parquet(BASE + "/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"] = pd.to_datetime(pos["charttime"])
c2 = duckdb.connect(r"<LOCAL_PATH>", read_only=True)
tim = c2.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                 + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
c2.close()
tim["icu_intime"]=pd.to_datetime(tim["icu_intime"]); tim["icu_outtime"]=pd.to_datetime(tim["icu_outtime"])
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)]
base["cva_img"] = base.stay_id.isin(during.stay_id.unique()).astype(int)

X = base[F15].astype(float); y = base["cva_img"].astype(int)
imp = SimpleImputer(strategy="median").fit(X)
clf = lgb.LGBMClassifier(n_estimators=300, num_leaves=31, learning_rate=0.05, max_depth=-1,
                         random_state=SEED, n_jobs=4, verbose=-1).fit(imp.transform(X), y)
print("MIMIC 训练完成 n=%d 阳性=%d" % (len(X), y.sum()))

# 南华
nh = pd.read_excel(r"<LOCAL_PATH>")
ren = {"first_anion_gap":"anion_gap","first_lactate":"lactate","first_ph":"ph","first_potassium":"potassium",
       "first_red_blood_cells":"rbc","first_sodium":"sodium"}
nh = nh.rename(columns=ren)
Xnh = nh[F15].astype(float); ynh = nh["cva"].astype(int)
print("南华 n=%d 阳性=%d (%.2f%%)" % (len(nh), ynh.sum(), 100*ynh.mean()))
p = clf.predict_proba(imp.transform(Xnh))[:,1]
auc = roc_auc_score(ynh, p)
print("南华 AUROC = %.4f | AUPRC = %.4f" % (auc, average_precision_score(ynh, p)))

rng = np.random.RandomState(SEED); boots=[]
for _ in range(1000):
    idx = rng.randint(0, len(ynh), len(ynh))
    if ynh.iloc[idx].nunique()<2: continue
    boots.append(roc_auc_score(ynh.iloc[idx], p[idx]))
lo,hi = np.percentile(boots,[2.5,97.5])
print("95%% CI = %.4f – %.4f" % (lo,hi))
print()
print("预测概率分布: min=%.4f median=%.4f max=%.4f" % (p.min(), np.median(p), p.max()))
print("阳性组均值=%.4f 阴性组均值=%.4f" % (p[ynh==1].mean(), p[ynh==0].mean()))
json.dump({"nanhua_auroc": float(auc), "ci":[float(lo),float(hi)], "n": int(len(nh)), "pos": int(ynh.sum())},
          open(BASE+"/results/06_external_nanhua.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
