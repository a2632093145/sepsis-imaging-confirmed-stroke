# -*- coding: utf-8 -*-
"""A5 重算门：全部数字从 parquet 现算并打印（不硬编码）。"""
import os, numpy as np, pandas as pd, duckdb
os.environ['OMP_NUM_THREADS']='1'
BASE = r"."
R = lambda f: pd.read_parquet(os.path.join(BASE, "data", f))

am = R("analysis_mimic.parquet")
oi = R("outcome_imaging_v3.parquet")
mo = R("outcome_mortality.parquet")
ps = R("psm_matched.parquet")
lm = R("landmark.parquet")
ec = R("analysis_eicu_v2.parquet")

n = len(am)
img = int(oi.cva_img.sum()); icd = int(oi.cva.sum())
both = int(((oi.cva==1)&(oi.cva_img==1)).sum())
print("cohort_n=%d" % n)
print("imaging_n=%d" % img)
print("icd_n=%d" % icd)
print("imaging_pct=%.2f" % (100*img/n))
print("icd_pct=%.2f" % (100*icd/n))
print("overlap_pct=%.1f" % (100*both/icd))
print("deaths=%d" % int(mo.hospital_expire_flag.sum()))
print("death_pct=%.2f" % (100*mo.hospital_expire_flag.mean()))

def orci(a,b,c,d):
    o=(a/(b-a))/(c/(d-c)); se=np.sqrt(1/a+1/(b-a)+1/c+1/(d-c))
    return o, np.exp(np.log(o)-1.96*se), np.exp(np.log(o)+1.96*se)

t=pd.crosstab(ps.grp, ps.died)
a=int(t.loc[1,1]); b=int(t.loc[1].sum()); c0=int(t.loc[0,1]); d=int(t.loc[0].sum())
o,lo,hi = orci(a,b,c0,d)
print("psm_pairs=%d" % min(b,d))
print("psm_mort_exp=%.1f" % (100*a/b))
print("psm_mort_ctrl=%.1f" % (100*c0/d))
print("psm_or=%.2f (%.2f-%.2f)" % (o,lo,hi))

t2=pd.crosstab(lm.stroke_lm, lm.died_lm)
a2=int(t2.loc[1,1]); b2=int(t2.loc[1].sum()); c2=int(t2.loc[0,1]); d2=int(t2.loc[0].sum())
o2,lo2,hi2 = orci(a2,b2,c2,d2)
print("landmark_n=%d" % len(lm))
print("landmark_or=%.2f (%.2f-%.2f)" % (o2,lo2,hi2))

# eICU 关联
ck = duckdb.connect()
m = ck.execute("select patientunitstayid, hospitaldischargestatus from read_parquet('data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd/patient.parquet')").fetchdf()
ck.close()
e = ec.merge(m, on="patientunitstayid", how="left")
e = e[e.hospitaldischargestatus.notna()].copy()
e["died"] = (e.hospitaldischargestatus=="Expired").astype(int)
t3=pd.crosstab(e.cva, e.died)
ae=int(t3.loc[1,1]); be=int(t3.loc[1].sum()); ce=int(t3.loc[0,1]); de=int(t3.loc[0].sum())
oe,loe,hie = orci(ae,be,ce,de)
print("eicu_n=%d" % len(e))
print("eicu_mort_exp=%.1f" % (100*ae/be))
print("eicu_mort_ctrl=%.1f" % (100*ce/de))
print("eicu_or=%.2f (%.2f-%.2f)" % (oe,loe,hie))
