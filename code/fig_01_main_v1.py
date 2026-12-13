# -*- coding: utf-8 -*-
"""四张图：ROC、校准、DCA、SHAP 条形。300 dpi。"""
import os
os.environ["OMP_NUM_THREADS"]="2"; os.environ["OPENBLAS_NUM_THREADS"]="2"
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_curve, roc_auc_score
import lightgbm as lgb, duckdb

BASE = r"."
FIG = BASE + "/figures"
os.makedirs(FIG, exist_ok=True)
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"figure.dpi":300})

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
imp = SimpleImputer(strategy="median").fit(Xtr)
clf = lgb.LGBMClassifier(n_estimators=400, num_leaves=31, learning_rate=0.05, random_state=SEED, n_jobs=2, verbose=-1)
clf.fit(imp.transform(Xtr), ytr)
p_te = clf.predict_proba(imp.transform(Xte))[:,1]

c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
mort = c.execute("select patientunitstayid, hospitaldischargestatus from read_parquet('" + B + "/patient.parquet')").fetchdf()
e = e.merge(mort, on="patientunitstayid", how="left")
e = e[e["hospitaldischargestatus"].notna()].copy()
e["died"] = (e["hospitaldischargestatus"]=="Expired").astype(int)
Xe = e[F15].astype(float); ye = e["died"].astype(int)
p_e = clf.predict_proba(imp.transform(Xe))[:,1]

# 1 ROC
fig,ax = plt.subplots(figsize=(4.2,4))
for nm,yt,pp,col in [("MIMIC-IV (internal)",yte.values,p_te,"#1f77b4"),("eICU (external)",ye.values,p_e,"#d62728")]:
    fpr,tpr,_ = roc_curve(yt,pp); auc = roc_auc_score(yt,pp)
    ax.plot(fpr,tpr,color=col,lw=1.6,label="%s, AUROC %.3f" % (nm,auc))
ax.plot([0,1],[0,1],"--",color="grey",lw=.8)
ax.set_xlabel("1 - Specificity"); ax.set_ylabel("Sensitivity"); ax.legend(frameon=False,fontsize=8,loc="lower right")
fig.tight_layout(); fig.savefig(FIG+"/Fig_ROC.png",dpi=300); plt.close(fig)

# 2 校准
fig,ax = plt.subplots(figsize=(4.2,4))
for nm,yt,pp,col in [("MIMIC-IV",yte.values,p_te,"#1f77b4"),("eICU",ye.values,p_e,"#d62728")]:
    bins=np.quantile(pp,np.linspace(0,1,11)); bins[0]=0; bins[-1]=1.0000001
    idx=np.clip(np.digitize(pp,bins)-1,0,9)
    xs,ys=[],[]
    for b in range(10):
        m=idx==b
        if m.sum()>10: xs.append(pp[m].mean()); ys.append(yt[m].mean())
    ax.plot(xs,ys,"o-",color=col,ms=3,lw=1.2,label=nm)
ax.plot([0,1],[0,1],"--",color="grey",lw=.8,label="ideal")
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed mortality"); ax.legend(frameon=False,fontsize=8)
fig.tight_layout(); fig.savefig(FIG+"/Fig_Calibration.png",dpi=300); plt.close(fig)

# 3 DCA
def dca(yt,pp,ts=np.arange(0.02,0.61,0.02)):
    n=len(yt); out=[]
    for t in ts:
        pred=pp>=t; tp=np.sum(pred&(yt==1)); fp=np.sum(pred&(yt==0))
        nb=tp/n - fp/n*(t/(1-t)); out.append(nb)
    return ts,np.array(out)
fig,ax = plt.subplots(figsize=(4.4,3.8))
for nm,yt,pp,col in [("MIMIC-IV",yte.values,p_te,"#1f77b4"),("eICU",ye.values,p_e,"#d62728")]:
    ts,nb = dca(yt,pp); ax.plot(ts,nb,color=col,lw=1.4,label=nm)
prev=y.mean(); ts=np.arange(0.02,0.61,0.02)
ax.plot(ts,[prev-(1-prev)*(t/(1-t)) for t in ts],"--",color="grey",lw=.8,label="treat all")
ax.axhline(0,color="black",lw=.6,ls=":")
ax.set_ylim(-0.05,0.25); ax.set_xlabel("Threshold probability"); ax.set_ylabel("Net benefit")
ax.legend(frameon=False,fontsize=8)
fig.tight_layout(); fig.savefig(FIG+"/Fig_DCA.png",dpi=300); plt.close(fig)

# 4 SHAP 条形
sh = pd.read_csv(BASE+"/results/09_shap_importance.csv").head(12).iloc[::-1]
fig,ax = plt.subplots(figsize=(4.4,3.8))
ax.barh(sh.feature, sh.mean_abs_shap, color="#4c72b0")
ax.set_xlabel("mean |SHAP value|"); fig.tight_layout()
fig.savefig(FIG+"/Fig_SHAP.png",dpi=300); plt.close(fig)
print("图已生成:", os.listdir(FIG))
