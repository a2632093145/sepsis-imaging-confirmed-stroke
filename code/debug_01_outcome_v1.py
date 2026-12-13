# -*- coding: utf-8 -*-
"""排查：为什么两次影像结局率差这么大（2.70% vs 12.98%）。"""
import duckdb, pandas as pd
BASE = r"."
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
pos = pd.read_parquet(BASE + "/data/radiology_pos_v3.parquet")
print("pos 行数:", len(pos), "| 唯一 (subject,hadm,charttime):", len(pos.drop_duplicates(["subject_id","hadm_id","charttime"])))
print("charttime dtype:", pos.charttime.dtype)
print(pos.head(3))

c2 = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c2.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                 + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
c2.close()
print()
print("tim 行数:", len(tim), "| 唯一 stay:", tim.stay_id.nunique(), "| 唯一 hadm:", tim.hadm_id.nunique())
print("tim 是否有重复 stay:", len(tim) - tim.stay_id.nunique())

pos["charttime"] = pd.to_datetime(pos["charttime"])
tim["icu_intime"] = pd.to_datetime(tim["icu_intime"]); tim["icu_outtime"] = pd.to_datetime(tim["icu_outtime"])
mm = pos.merge(tim, on=["subject_id","hadm_id"], how="inner")
print()
print("合并后行数:", len(mm))
inside = mm[(mm.charttime >= mm.icu_intime) & (mm.charttime <= mm.icu_outtime)]
print("落在 ICU 窗口内:", len(inside), "| 唯一 stay:", inside.stay_id.nunique())
print("每次报告的窗口命中数分布:", inside.groupby(["subject_id","hadm_id","charttime"]).size().value_counts().head())
