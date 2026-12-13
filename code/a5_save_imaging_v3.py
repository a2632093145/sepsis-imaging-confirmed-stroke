# -*- coding: utf-8 -*-
"""固化 v3 影像结局（548），供 A5 重算门读取。"""
import os, pandas as pd, duckdb
os.environ['OMP_NUM_THREADS']='1'
BASE = r"."
base = pd.read_parquet(BASE+"/data/analysis_mimic.parquet")
pos = pd.read_parquet(BASE+"/data/radiology_pos_v3.parquet")
pos = pos[pos["trig"].notna()].copy(); pos["charttime"]=pd.to_datetime(pos["charttime"])
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf(); c.close()
tim["icu_intime"]=pd.to_datetime(tim.icu_intime); tim["icu_outtime"]=pd.to_datetime(tim.icu_outtime)
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.charttime>=mm.icu_intime)&(mm.charttime<=mm.icu_outtime)]
out = base[["stay_id","hadm_id","cva"]].copy()
out["cva_img"] = out.stay_id.isin(during.stay_id.unique()).astype(int)
out.to_parquet(BASE+"/data/outcome_imaging_v3.parquet", index=False)
print("saved n_img=", int(out.cva_img.sum()))
