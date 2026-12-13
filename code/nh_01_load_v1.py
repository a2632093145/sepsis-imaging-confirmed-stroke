# -*- coding: utf-8 -*-
"""南华 155 例真金标准验证：MIMIC 模型直接应用。"""
import pandas as pd, numpy as np, warnings, glob, os
warnings.filterwarnings("ignore")
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
import lightgbm as lgb, duckdb

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42

# 找南华 155 表
cands = glob.glob(r"<LOCAL_PATH>") +         glob.glob(r"<LOCAL_PATH>") +         glob.glob(r"<LOCAL_PATH>")
print("候选表:", cands)
p = cands[0]
raw = pd.read_excel(p)
print("列:", list(raw.columns))
print("行数:", len(raw))
print(raw.head(3).to_string())
