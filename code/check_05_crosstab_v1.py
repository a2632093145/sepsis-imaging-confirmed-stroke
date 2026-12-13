# -*- coding: utf-8 -*-
"""核对：影像确诊集合（v3, 548）与 ICD 口径（1,309）的交叉表必须与正文一致。"""
import os
os.environ['OMP_NUM_THREADS']='1'; os.environ['OPENBLAS_NUM_THREADS']='1'
import pandas as pd, numpy as np, duckdb, json
BASE = r"."
base = pd.read_parquet(BASE+"/data/analysis_mimic.parquet")
pos = pd.read_parquet(BASE+"/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"]=pd.to_datetime(pos["charttime"])
c = duckdb.connect(r"<LOCAL_PATH>", read_only=True)
tim = c.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf(); c.close()
tim["icu_intime"]=pd.to_datetime(tim.icu_intime); tim["icu_outtime"]=pd.to_datetime(tim.icu_outtime)
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)]
img_ids = set(during.stay_id.unique())
base["cva_img"] = base.stay_id.isin(img_ids).astype(int)
print("影像确诊 stay 数:", base.cva_img.sum(), "| ICD 卒中标:", base.cva.sum())
ct = pd.crosstab(base.cva, base.cva_img)
print(ct)
n_icd = int(base.cva.sum()); n_both = int(ct.loc[1,1]) if 1 in ct.index and 1 in ct.columns else 0
print("ICD 阳性中有影像确认: %d/%d = %.1f%%" % (n_both, n_icd, 100*n_both/n_icd))
json.dump({"n_img":int(base.cva_img.sum()),"n_icd":n_icd,"n_both":n_both,
           "pct":round(100*n_both/n_icd,1)},
          open(BASE+"/results/91_crosstab_v3.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
