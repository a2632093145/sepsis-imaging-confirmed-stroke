# -*- coding: utf-8 -*-
"""敏感性：ICD 口径下的关联 + eICU 外部重复。"""
import pandas as pd, numpy as np, warnings, json, duckdb
warnings.filterwarnings("ignore")
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

BASE = r"."
SEED=42
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
df["died"]=df.hospital_expire_flag.astype(int)
COV = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","vp"]

def crude(df, exp):
    a=int(df[df[exp]==1].died.sum()); b=int((df[exp]==1).sum())
    c=int(df[df[exp]==0].died.sum()); d=int((df[exp]==0).sum())
    orr=(a/(b-a))/(c/(d-c)); se=np.sqrt(1/a+1/(b-a)+1/c+1/(d-c))
    return {"exp_n":b,"exp_deaths":a,"ctrl_n":d,"ctrl_deaths":c,
            "mort_exp":"%.1f%%"%(100*a/b),"mort_ctrl":"%.1f%%"%(100*c/d),
            "OR":round(float(orr),3),"CI":[round(float(np.exp(np.log(orr)-1.96*se)),3),round(float(np.exp(np.log(orr)+1.96*se)),3)]}

print("=== MIMIC：ICD 口径卒中（敏感性分析）===")
r1 = crude(df, "cva"); print(json.dumps(r1, ensure_ascii=False))

print()
print("=== eICU：时间锚定卒中 → 院内死亡（外部重复）===")
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
mort = c.execute("select patientunitstayid, hospitaldischargestatus from read_parquet('" + B + "/patient.parquet')").fetchdf()
e = e.merge(mort, on="patientunitstayid", how="left")
e = e[e.hospitaldischargestatus.notna()].copy()
e["died"] = (e.hospitaldischargestatus=="Expired").astype(int)
r2 = crude(e, "cva"); print(json.dumps(r2, ensure_ascii=False))

# eICU 多因素校正
COV_E = [f for f in COV if f not in ("abx","hld")]
X = e[COV_E].astype(float)
Xi = SimpleImputer(strategy="median").fit_transform(X)
Xs = StandardScaler().fit_transform(Xi)
import statsmodels.api as sm
Xm = sm.add_constant(pd.DataFrame(Xs, columns=COV_E, index=e.index).assign(stroke=e.cva.values))
res = sm.Logit(e.died.values, Xm).fit(disp=0)
print("eICU 校正 OR(卒中) = %.2f (95%% CI %.2f–%.2f), p=%.4g" % (
    np.exp(res.params["stroke"]), np.exp(res.conf_int().loc["stroke"][0]),
    np.exp(res.conf_int().loc["stroke"][1]), res.pvalues["stroke"]))

json.dump({"mimic_icd":r1, "eicu_crude":r2,
           "eicu_adj_or": round(float(np.exp(res.params["stroke"])),3),
           "eicu_adj_ci":[round(float(np.exp(res.conf_int().loc["stroke"][0])),3),
                          round(float(np.exp(res.conf_int().loc["stroke"][1])),3)]},
          open(BASE+"/results/12_sensitivity.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print()
print("已存 12_sensitivity.json")
