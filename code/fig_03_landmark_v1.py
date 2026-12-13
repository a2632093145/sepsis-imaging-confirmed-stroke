# -*- coding: utf-8 -*-
"""Fig4 重绘：地标分析后的累积死亡曲线（消除不死时间偏倚）。"""
import os
os.environ["OMP_NUM_THREADS"]="2"
import pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = r"."
d = pd.read_parquet(BASE + "/data/landmark.parquet")
plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False})

def km(df):
    t = df["t_after"].values; e = df["died_lm"].values
    ts=[0.0]; ss=[1.0]; s=1.0
    for u in np.sort(np.unique(t[e==1])):
        at_risk=(t>=u).sum(); ev=((t==u)&(e==1)).sum()
        if at_risk>0 and ev>0:
            s*= (1-ev/at_risk); ts.append(u); ss.append(s)
    return np.array(ts), np.array(ss)

fig,ax = plt.subplots(figsize=(4.3,3.2))
for g,col,lab in [(1,"#d7191c","New-onset stroke ≤7 d"),(0,"#2c7fb8","No stroke ≤7 d")]:
    sub = d[d.stroke_lm==g]
    ts,ss = km(sub)
    ax.step(ts+7, 1-ss, where="post", color=col, lw=1.5, label="%s (n=%d)"%(lab,len(sub)))
ax.axvline(7, ls=":", color="grey", lw=.8)
ax.set_xlabel("Days since ICU admission"); ax.set_ylabel("Cumulative mortality")
ax.set_xlim(7,30); ax.set_ylim(0,0.30); ax.legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig(BASE+"/figures/Fig4_cuminc_landmark.png", dpi=300); plt.close(fig)
print("已生成 Fig4_cuminc_landmark.png")
