# -*- coding: utf-8 -*-
"""方向 B：新发卒中（影像确诊）→ 院内死亡，倾向性评分匹配。"""
import pandas as pd, numpy as np, warnings, json, duckdb
warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from scipy import stats
import statsmodels.api as sm

BASE = r"."
SEED = 42

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
pos = pd.read_parquet(BASE + "/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"] = pd.to_datetime(pos["charttime"])
c2 = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c2.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                 + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
c2.close()
tim["icu_intime"]=pd.to_datetime(tim["icu_intime"]); tim["icu_outtime"]=pd.to_datetime(tim["icu_outtime"])
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)]
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
df["stroke"] = df.stay_id.isin(during.stay_id.unique()).astype(int)
df["died"] = df.hospital_expire_flag.astype(int)
print("队列 %d | 新发卒中 %d (%.2f%%) | 院内死亡 %d (%.2f%%)" %
      (len(df), df.stroke.sum(), 100*df.stroke.mean(), df.died.sum(), 100*df.died.mean()))

COV = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","vp"]
Xc = df[COV].astype(float)
imp = SimpleImputer(strategy="median").fit(Xc)
Xs = StandardScaler().fit(imp.transform(Xc)).transform(imp.transform(Xc))
ps = LogisticRegression(max_iter=2000).fit(Xs, df.stroke).predict_proba(Xs)[:,1]
df["ps"] = ps
df["logit_ps"] = np.log(np.clip(ps,1e-6,1-1e-6)/(1-np.clip(ps,1e-6,1-1e-6)))

# 1:1 最近邻匹配，卡钳 0.2*SD(logit)
treat = df[df.stroke==1].copy()
ctrl  = df[df.stroke==0].copy()
caliper = 0.2 * df.logit_ps.std()
used = set(); pairs = []
for _, t in treat.sort_values("logit_ps").iterrows():
    d = (ctrl.logit_ps - t.logit_ps).abs()
    d = d[~ctrl.index.isin(used)]
    if len(d)==0: break
    j = d.idxmin()
    if d.loc[j] <= caliper:
        used.add(j); pairs.append((t.name, j))
print("匹配对:", len(pairs), "| 卡钳:", round(caliper,4))

ti = [a for a,b in pairs]; ci = [b for a,b in pairs]
m = df.loc[ti+ci].copy(); m["grp"] = [1]*len(ti)+[0]*len(ci)

def smd(a,b):
    return abs(a.mean()-b.mean()) / np.sqrt((a.var()+b.var())/2)

rows=[]
for f in COV:
    rows.append({"covariate":f,
                 "smd_before": round(float(smd(df[df.stroke==1][f], df[df.stroke==0][f])),3),
                 "smd_after":  round(float(smd(m[m.grp==1][f], m[m.grp==0][f])),3),
                 "mean_stroke": round(float(m[m.grp==1][f].mean()),2),
                 "mean_ctrl":   round(float(m[m.grp==0][f].mean()),2)})
smd_tab = pd.DataFrame(rows)
smd_tab.to_csv(BASE+"/results/11_PSM_SMD.csv", index=False, encoding="utf-8-sig")
print()
print(smd_tab.to_string(index=False))

# 结局
a = int(m[m.grp==1].died.sum()); b = int((m.grp==1).sum())
c_ = int(m[m.grp==0].died.sum()); d_ = int((m.grp==0).sum())
print()
print("匹配后：卒中组死亡 %d/%d (%.1f%%) | 对照组 %d/%d (%.1f%%)" % (a,b,100*a/b,c_,d_,100*c_/d_))
tab = np.array([[a, b-a],[c_, d_-c_]])
chi2, p, _, _ = stats.chi2_contingency(tab)
orr = (a/(b-a))/(c_/(d_-c_))
se = np.sqrt(1/a + 1/(b-a) + 1/c_ + 1/(d_-c_))
ci = (np.exp(np.log(orr)-1.96*se), np.exp(np.log(orr)+1.96*se))
print("OR = %.2f (95%% CI %.2f–%.2f), p = %.4f" % (orr, ci[0], ci[1], p))

# 多因素校正（全队列）
X = sm.add_constant(df[COV].fillna(df[COV].median()).assign(stroke=df.stroke))
res = sm.Logit(df.died, X).fit(disp=0)
adj_or = np.exp(res.params["stroke"]); adj_ci = np.exp(res.conf_int().loc["stroke"]).values
print("全队列多因素校正 OR(卒中) = %.2f (95%% CI %.2f–%.2f), p = %.4g" %
      (adj_or, adj_ci[0], adj_ci[1], res.pvalues["stroke"]))

json.dump({"n":int(len(df)),"n_stroke":int(df.stroke.sum()),"n_died":int(df.died.sum()),
           "pairs":len(pairs),"mortality_stroke":"%d/%d"%(a,b),"mortality_ctrl":"%d/%d"%(c_,d_),
           "or_matched":round(float(orr),3),"or_ci":[round(float(ci[0]),3),round(float(ci[1]),3)],"p_matched":float(p),
           "or_adjusted":round(float(adj_or),3),"or_adjusted_ci":[round(float(adj_ci[0]),3),round(float(adj_ci[1]),3)],
           "p_adjusted":float(res.pvalues["stroke"])},
          open(BASE+"/results/11_PSM_result.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
m.to_parquet(BASE+"/data/psm_matched.parquet", index=False)
print()
print("已存 11_PSM_result.json / 11_PSM_SMD.csv / data/psm_matched.parquet")
