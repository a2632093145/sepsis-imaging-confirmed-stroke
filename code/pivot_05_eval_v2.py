# -*- coding: utf-8 -*-
"""死亡模型：校准、DCA、SHAP、最优阈值指标。"""
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score, roc_curve, confusion_matrix
import lightgbm as lgb, duckdb
import shap

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
imp = SimpleImputer(strategy="median").fit(Xtr)
clf = lgb.LGBMClassifier(n_estimators=400, num_leaves=31, learning_rate=0.05, random_state=SEED, n_jobs=4, verbose=-1)
clf.fit(imp.transform(Xtr), ytr)
p_te = clf.predict_proba(imp.transform(Xte))[:,1]

# eICU
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
mort = c.execute("select patientunitstayid, hospitaldischargestatus from read_parquet('" + B + "/patient.parquet')").fetchdf()
e = e.merge(mort, on="patientunitstayid", how="left")
e = e[e["hospitaldischargestatus"].notna()].copy()
e["died"] = (e["hospitaldischargestatus"]=="Expired").astype(int)
Xe = e[F15].astype(float); ye = e["died"].astype(int)
print("DEBUG Xe shape:", Xe.shape, "| Xtr shape:", Xtr.shape, "| cols:", list(Xe.columns) == F15)
p_e = clf.predict_proba(imp.transform(Xe))[:,1]

def ece(yt,p,n=10):
    b=np.clip(np.digitize(p,np.linspace(0,1,n+1))-1,0,n-1); e=0.0
    for i in range(n):
        m=b==i
        if m.sum(): e += m.mean()*abs(yt[m].mean()-p[m].mean())
    return float(e)

def at_youden(yt,p):
    fpr,tpr,thr = roc_curve(yt,p)
    j = tpr-fpr; k = int(np.argmax(j)); t = thr[k]
    pred = (p>=t).astype(int)
    tn,fp,fn,tp = confusion_matrix(yt,pred).ravel()
    return {"threshold":round(float(t),3),"sensitivity":round(tp/(tp+fn),3),
            "specificity":round(tn/(tn+fp),3),"accuracy":round((tp+tn)/len(yt),3),
            "f1":round(2*tp/(2*tp+fp+fn),3)}

out = {
 "mimic": {"auroc": round(roc_auc_score(yte,p_te),4), "ece": round(ece(yte.values,p_te),4),
           "youden": at_youden(yte.values,p_te)},
 "eicu":  {"auroc": round(roc_auc_score(ye,p_e),4), "ece": round(ece(ye.values,p_e),4),
           "youden": at_youden(ye.values,p_e)},
}
print(json.dumps(out, ensure_ascii=False, indent=1))

# SHAP top10
Xsh = imp.transform(Xte.sample(min(3000,len(Xte)), random_state=SEED))
expl = shap.TreeExplainer(clf)
sv = expl.shap_values(Xsh)
if isinstance(sv, list): sv = sv[1]
imp_shap = pd.DataFrame({"feature":F15, "mean_abs_shap": np.abs(sv).mean(0)}).sort_values("mean_abs_shap", ascending=False)
print()
print("=== SHAP 重要性 Top10 ===")
print(imp_shap.head(10).to_string(index=False))
imp_shap.to_csv(BASE+"/results/09_shap_importance.csv", index=False, encoding="utf-8-sig")

# 校准分箱
bins = np.linspace(0,1,11)
rows=[]
for nm,yt,pp in [("MIMIC",yte.values,p_te),("eICU",ye.values,p_e)]:
    idx = np.clip(np.digitize(pp,bins)-1,0,9)
    for b in range(10):
        m = idx==b
        if m.sum()>0: rows.append({"cohort":nm,"bin":b,"n":int(m.sum()),"pred":round(float(pp[m].mean()),4),"obs":round(float(yt[m].mean()),4)})
pd.DataFrame(rows).to_csv(BASE+"/results/09_calibration.csv", index=False, encoding="utf-8-sig")
json.dump(out, open(BASE+"/results/09_metrics.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print()
print("已存 09_shap_importance.csv / 09_calibration.csv / 09_metrics.json")