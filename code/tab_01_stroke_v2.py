import os
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
# -*- coding: utf-8 -*-
"""Table 1（卒中 vs 对照，匹配前后）+ Table 2（发生率与 OR）。"""
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
BASE = r"."
COV = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","vp"]
BIN = ["hf","htn","hld","pna","vp"]

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
psm = pd.read_parquet(BASE + "/data/psm_matched.parquet")

# 重建 viability 标记
pos = pd.read_parquet(BASE + "/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"]=pd.to_datetime(pos["charttime"])
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf(); c.close()
tim["icu_intime"]=pd.to_datetime(tim.icu_intime); tim["icu_outtime"]=pd.to_datetime(tim.icu_outtime)
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)]
df["stroke"] = df.stay_id.isin(during.stay_id.unique()).astype(int)
df = df.merge(psm[["stay_id","grp"]], on="stay_id", how="left")

def smd(a,b):
    a=pd.to_numeric(a,errors="coerce").dropna(); b=pd.to_numeric(b,errors="coerce").dropna()
    if len(a)<2 or len(b)<2: return np.nan
    return abs(a.mean()-b.mean())/np.sqrt((a.var()+b.var())/2)

un_s = df[df.stroke==1]; un_c = df[df.stroke==0]
m_s = psm[psm.grp==1]; m_c = psm[psm.grp==0]

rows=[]
rows.append({"Variable":"N","Unmatched_stroke":str(len(un_s)),"Unmatched_control":str(len(un_c)),
             "SMD_before":"","Matched_stroke":str(len(m_s)),"Matched_control":str(len(m_c)),"SMD_after":""})
rows.append({"Variable":"In-hospital death, n (%)",
             "Unmatched_stroke":"%d (%.1f%%)"%(un_s.hospital_expire_flag.sum(),100*un_s.hospital_expire_flag.mean()),
             "Unmatched_control":"%d (%.1f%%)"%(un_c.hospital_expire_flag.sum(),100*un_c.hospital_expire_flag.mean()),
             "SMD_before":"%.3f"%smd(un_s.hospital_expire_flag,un_c.hospital_expire_flag),
             "Matched_stroke":"%d (%.1f%%)"%(m_s.died.sum(),100*m_s.died.mean()),
             "Matched_control":"%d (%.1f%%)"%(m_c.died.sum(),100*m_c.died.mean()),
             "SMD_after":"%.3f"%smd(m_s.died,m_c.died)})
for f in COV:
    if f in BIN:
        fmt=lambda x: "%d (%.1f%%)"%(int(pd.to_numeric(x,errors='coerce').sum()), 100*pd.to_numeric(x,errors='coerce').mean())
    else:
        fmt=lambda x: "%.1f (%.1f)"%(pd.to_numeric(x,errors='coerce').mean(), pd.to_numeric(x,errors='coerce').std())
    rows.append({"Variable":f,
        "Unmatched_stroke":fmt(un_s[f]),"Unmatched_control":fmt(un_c[f]),
        "SMD_before":"%.3f"%smd(un_s[f],un_c[f]),
        "Matched_stroke":fmt(m_s[f]),"Matched_control":fmt(m_c[f]),
        "SMD_after":"%.3f"%smd(m_s[f],m_c[f])})
t1 = pd.DataFrame(rows)
t1.to_csv(BASE+"/results/14_Table1_stroke.csv", index=False, encoding="utf-8-sig")
open(BASE+"/results/14_Table1_stroke.md","w",encoding="utf-8").write(t1.to_markdown(index=False))
print(t1.to_string(index=False))