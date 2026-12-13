# -*- coding: utf-8 -*-
import pandas as pd, io, sys, json
BASE = r"."
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
info = {"cols": list(e.columns), "missing": [f for f in F15 if f not in e.columns],
        "shape": list(e[F15].shape), "dtypes": {k:str(v) for k,v in e[F15].dtypes.items()}}
open(BASE + "/results/_debug_eicu_cols.json","w",encoding="utf-8").write(json.dumps(info, ensure_ascii=False, indent=1))
print("written")
