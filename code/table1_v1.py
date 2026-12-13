# -*- coding: utf-8 -*-
"""Table 1 基线表：MIMIC 训练 / MIMIC 测试 / eICU。"""
import pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from scipy import stats

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42
CONT = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc"]
BIN  = ["hf","htn","hld","pna","abx","vp"]

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
itr, ite = train_test_split(np.arange(len(df)), test_size=0.3, stratify=y, random_state=SEED)
tr, te = df.iloc[itr], df.iloc[ite]
e = pd.read_parquet(BASE + "/data/analysis_eicu_v2.parquet")

def cont_stats(s):
    s = pd.to_numeric(s, errors="coerce").dropna()
    return "%.2f (%.2f)" % (s.mean(), s.std()), len(s)
def bin_stats(s):
    v = pd.to_numeric(s, errors="coerce")
    return "%d (%.1f%%)" % (int(v.sum()), 100*v.mean()), int(v.notna().sum())

rows = []
rows.append({"变量":"N","训练集":str(len(tr)),"测试集":str(len(te)),"eICU":str(len(e)),"p(训练vs测试)":"—"})
rows.append({"变量":"院内死亡 n(%)","训练集":"%d (%.1f%%)"%(tr.hospital_expire_flag.sum(),100*tr.hospital_expire_flag.mean()),
             "测试集":"%d (%.1f%%)"%(te.hospital_expire_flag.sum(),100*te.hospital_expire_flag.mean()),
             "eICU":"—","p(训练vs测试)":"—"})
for f in CONT:
    a = pd.to_numeric(tr[f], errors="coerce").dropna(); b = pd.to_numeric(te[f], errors="coerce").dropna()
    p = stats.ttest_ind(a,b,equal_var=False).pvalue if len(a)>2 and len(b)>2 else np.nan
    rows.append({"变量":f,"训练集":cont_stats(tr[f])[0],"测试集":cont_stats(te[f])[0],
                 "eICU":cont_stats(e[f])[0],"p(训练vs测试)":("%.3f"%p) if p==p else "—"})
for f in BIN:
    a = pd.to_numeric(tr[f], errors="coerce").dropna(); b = pd.to_numeric(te[f], errors="coerce").dropna()
    try: p = stats.chi2_contingency(pd.crosstab(pd.concat([a,b]), [0]*len(a)+[1]*len(b)))[1]
    except Exception: p = np.nan
    rows.append({"变量":f+" n(%)","训练集":bin_stats(tr[f])[0],"测试集":bin_stats(te[f])[0],
                 "eICU":bin_stats(e[f])[0],"p(训练vs测试)":("%.3f"%p) if p==p else "—"})
t1 = pd.DataFrame(rows)
t1.to_csv(BASE+"/results/10_Table1.csv", index=False, encoding="utf-8-sig")
open(BASE+"/results/10_Table1.md","w",encoding="utf-8").write(t1.to_markdown(index=False))
print(t1.to_string(index=False))
