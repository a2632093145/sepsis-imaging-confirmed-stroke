# -*- coding: utf-8 -*-
"""修正不死时间偏倚：7 天地标分析（landmark）。"""
import pandas as pd, numpy as np, warnings, json, duckdb
warnings.filterwarnings("ignore")
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
import statsmodels.api as sm

BASE = r"."
COV = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","vp"]

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
pos = pd.read_parquet(BASE + "/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"] = pd.to_datetime(pos["charttime"])

c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
ids = ",".join(str(int(x)) for x in base.hadm_id.unique())
adm = c.execute("select hadm_id, dischtime, deathtime from mimiciv_hosp.admissions where hadm_id in (" + ids + ")").fetchdf()
c.close()
tim["icu_intime"]=pd.to_datetime(tim["icu_intime"]); tim["icu_outtime"]=pd.to_datetime(tim["icu_outtime"])
adm["deathtime"]=pd.to_datetime(adm["deathtime"]); adm["dischtime"]=pd.to_datetime(adm["dischtime"])

mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
mm = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)].copy()
mm["t_stroke"] = (mm.charttime-mm.icu_intime).dt.total_seconds()/86400
first = mm.groupby("stay_id")["t_stroke"].min().rename("t_stroke")

df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left").merge(tim[["stay_id","icu_intime"]], on="stay_id", how="left").merge(adm[["hadm_id","deathtime","dischtime"]], on="hadm_id", how="left").merge(first, on="stay_id", how="left")
df["died"]=df.hospital_expire_flag.astype(int)
df["t_end"] = np.where(df.died==1, (df.deathtime-df.icu_intime).dt.total_seconds()/86400,
                                  (df.dischtime-df.icu_intime).dt.total_seconds()/86400)
print("队列 %d | 有卒中 %d | 死亡 %d" % (len(df), df.t_stroke.notna().sum(), df.died.sum()))
print("卒中距入 ICU 中位时间: %.2f 天 (IQR %.2f–%.2f)" % (
    df.t_stroke.median(), df.t_stroke.quantile(.25), df.t_stroke.quantile(.75)))

LM = 7.0
surv = df[(df.t_end > LM) | ((df.died==0) & (df.t_end > LM))].copy()
surv = surv[surv.t_end.notna() & (surv.t_end > LM)]
surv["stroke_lm"] = ((surv.t_stroke.notna()) & (surv.t_stroke <= LM)).astype(int)
surv["died_lm"] = np.where(surv.died==1, 1, 0)
surv["t_after"] = surv.t_end - LM
print()
print("地标 n=%d | 7 天内卒中 %d | 7 天后死亡 %d" % (len(surv), surv.stroke_lm.sum(), surv.died_lm.sum()))

a=int(surv[surv.stroke_lm==1].died_lm.sum()); b=int((surv.stroke_lm==1).sum())
cc=int(surv[surv.stroke_lm==0].died_lm.sum()); d=int((surv.stroke_lm==0).sum())
orr=(a/(b-a))/(cc/(d-cc)); se=np.sqrt(1/a+1/(b-a)+1/cc+1/(d-cc))
print("地标分析：卒中组死亡 %d/%d (%.1f%%) | 对照 %d/%d (%.1f%%)" % (a,b,100*a/b,cc,d,100*cc/d))
print("OR = %.2f (95%% CI %.2f–%.2f)" % (orr, np.exp(np.log(orr)-1.96*se), np.exp(np.log(orr)+1.96*se)))

X = surv[COV].astype(float); Xi = SimpleImputer(strategy="median").fit_transform(X)
Xs = StandardScaler().fit_transform(Xi)
Xm = sm.add_constant(pd.DataFrame(Xs, columns=COV, index=surv.index).assign(stroke=surv.stroke_lm.values))
res = sm.Logit(surv.died_lm.values, Xm).fit(disp=0)
print("地标校正 OR(卒中) = %.2f (95%% CI %.2f–%.2f), p=%.4g" % (
    np.exp(res.params["stroke"]), np.exp(res.conf_int().loc["stroke"][0]),
    np.exp(res.conf_int().loc["stroke"][1]), res.pvalues["stroke"]))

json.dump({"landmark_days":LM,"n":int(len(surv)),"exposed":b,"ctrl":d,
           "mort_exp":"%.1f%%"%(100*a/b),"mort_ctrl":"%.1f%%"%(100*cc/d),
           "or":round(float(orr),3),"ci":[round(float(np.exp(np.log(orr)-1.96*se)),3),round(float(np.exp(np.log(orr)+1.96*se)),3)],
           "adj_or":round(float(np.exp(res.params["stroke"])),3),
           "adj_ci":[round(float(np.exp(res.conf_int().loc["stroke"][0])),3),round(float(np.exp(res.conf_int().loc["stroke"][1])),3)]},
          open(BASE+"/results/13_landmark.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
surv.assign(grp=surv.stroke_lm)[["stay_id","stroke_lm","died_lm","t_after","grp"]].to_parquet(BASE+"/data/landmark.parquet", index=False)
print("已存 13_landmark.json")
