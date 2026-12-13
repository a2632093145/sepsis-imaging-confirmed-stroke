# -*- coding: utf-8 -*-
import pandas as pd
BASE = r"."
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
print("列:", list(e.columns))
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
print("F15 存在:", [f for f in F15 if f in e.columns])
Xe = e[F15]
print("形状:", Xe.shape)
print(Xe.dtypes)
