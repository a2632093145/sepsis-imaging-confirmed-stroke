# -*- coding: utf-8 -*-
"""核对：抽几名病人把 15 个特征回原始表验证，排除取数错误。"""
import duckdb, pandas as pd
BASE = r"."
df = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)

# 取 3 名卒中 + 3 名非卒中做逐项核对
sample = pd.concat([df[df.cva==1].head(3), df[df.cva==0].head(3)])
ids = ",".join(str(int(x)) for x in sample.stay_id)
raw = c.execute("""
select stay_id, aniongap_min, sodium_min, potassium_min from mimiciv_derived.first_day_lab where stay_id in (""" + ids + """)
""").fetchdf()
print("=== 与 first_day_lab 对照（anion_gap/sodium/potassium）===")
m = sample.merge(raw, on="stay_id", how="left")
for _, r in m.iterrows():
    print(f"  stay={int(r.stay_id)} 我的 aniongap={r.anion_gap} 原始={r.aniongap_min} | sodium {r.sodium}/{r.sodium_min} | K {r.potassium}/{r.potassium_min}")

# 独立性检验：这些特征与结局到底有没有相关性
print()
print("=== 卡方/相关检验（结局 vs 各特征）===")
from scipy import stats
for f in ["age","gcs","anion_gap","sodium","hf","htn","hld","pna","vp"]:
    v = df[f].astype(float); m = v.notna()
    r, p = stats.pointbiserialr(df.loc[m,"cva"], v[m])
    sig = "**" if p < 0.01 else ("*" if p < 0.05 else "")
    print(f"  {f:10s} r={r:+.4f}  p={p:.3e} {sig}")

# 检查结局是否混入大量入院时已卒中（看卒中组与对照的 ICU 住院日分布）
print()
print("=== 卒中组 vs 非卒中组 ICU 停留日 ===")
print(df.groupby("cva").los_icu.describe()[["mean","50%","max"]])
c.close()
