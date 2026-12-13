# -*- coding: utf-8 -*-
"""合并方向四张图：发生率对照、OR 森林图、SMD Love plot、累积死亡曲线。"""
import os
os.environ["OMP_NUM_THREADS"]="2"; os.environ["OPENBLAS_NUM_THREADS"]="2"
import pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import duckdb

BASE = r"."
FIG = BASE + "/figures"; os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False})

# ---- 图1 发生率对照 ----
labels = ["Imaging-confirmed\n(new-onset)","ICD secondary\n(acute codes)","Published cohort\n(TIA/sequelae)","eICU\n(diagnosisoffset)"]
vals = [2.65, 6.34, 13.35, 2.21]
ns   = ["548/20,641","1,309/20,641","2,783/20,841","556/25,176"]
cols = ["#2c7fb8","#fdae61","#d7191c","#99d8c9"]
fig,ax = plt.subplots(figsize=(5.2,3.4))
bars = ax.bar(range(len(vals)), vals, color=cols, width=.62)
for i,(v,n) in enumerate(zip(vals,ns)):
    ax.text(i, v+0.25, "%.2f%%" % v, ha="center", fontsize=9, fontweight="bold")
    ax.text(i, v/2, n, ha="center", fontsize=7, color="white", rotation=90)
ax.set_xticks(range(len(vals))); ax.set_xticklabels(labels, fontsize=7.5)
ax.set_ylabel("Incidence of stroke (%)"); ax.set_ylim(0,15.5)
ax.axhline(2.65, ls=":", color="#2c7fb8", lw=.8)
fig.tight_layout(); fig.savefig(FIG+"/Fig1_incidence.png", dpi=300); plt.close(fig)

# ---- 图2 森林图 ----
rows = [
 ("Imaging-confirmed, PSM (primary)", 1.42, 1.07, 1.87),
 ("Imaging-confirmed, adjusted",      2.16, 1.75, 2.67),
 ("ICD secondary, unadjusted",        1.96, 1.72, 2.24),
 ("eICU replication, unadjusted",     1.95, 1.61, 2.35),
 ("eICU replication, adjusted",       1.56, 1.27, 1.91),
]
fig,ax = plt.subplots(figsize=(4.8,3.0))
ys = np.arange(len(rows))[::-1]
for y,(lab,o,lo,hi) in zip(ys,rows):
    ax.plot([lo,hi],[y,y], color="#333", lw=1.2)
    ax.plot(o, y, "o", color="#d7191c" if "primary" in lab else "#2c7fb8", ms=6)
    ax.text(hi+0.06, y, "%.2f (%.2f-%.2f)" % (o,lo,hi), va="center", fontsize=7)
ax.axvline(1, ls="--", color="grey", lw=.8)
ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows], fontsize=7.5)
ax.set_xlabel("Odds ratio for in-hospital mortality"); ax.set_xlim(0.8,3.2)
fig.tight_layout(); fig.savefig(FIG+"/Fig2_forest.png", dpi=300); plt.close(fig)

# ---- 图3 SMD Love plot ----
smd = pd.read_csv(BASE+"/results/11_PSM_SMD.csv")
fig,ax = plt.subplots(figsize=(4.2,4.0))
yy = np.arange(len(smd))
ax.scatter(smd.smd_before, yy, color="#d7191c", s=22, label="Before matching", zorder=3)
ax.scatter(smd.smd_after,  yy, color="#2c7fb8", s=22, label="After matching", zorder=3)
for i,r in smd.iterrows():
    ax.plot([r.smd_before, r.smd_after],[i,i], color="grey", lw=.7, zorder=1)
ax.axvline(0.1, ls="--", color="grey", lw=.8)
ax.set_yticks(yy); ax.set_yticklabels(smd.covariate, fontsize=8)
ax.set_xlabel("Standardized mean difference"); ax.legend(frameon=False, fontsize=7.5, loc="lower right")
fig.tight_layout(); fig.savefig(FIG+"/Fig3_love.png", dpi=300); plt.close(fig)

# ---- 图4 累积死亡曲线（KM）----
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
psm = pd.read_parquet(BASE + "/data/psm_matched.parquet")
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
ids = ",".join(str(int(x)) for x in psm.hadm_id.unique())
adm = c.execute("select hadm_id, dischtime, deathtime from mimiciv_hosp.admissions where hadm_id in (" + ids + ")").fetchdf()
tim = c.execute("select stay_id, icu_intime from mimiciv_derived.icustay_detail where stay_id in ("
                + ",".join(str(int(x)) for x in psm.stay_id.unique()) + ")").fetchdf()
c.close()
d = psm.merge(adm, on="hadm_id", how="left").merge(tim, on="stay_id", how="left")
d["icu_intime"]=pd.to_datetime(d.icu_intime); d["deathtime"]=pd.to_datetime(d.deathtime); d["dischtime"]=pd.to_datetime(d.dischtime)
d["t_end"] = np.where(d.died==1, (d.deathtime-d.icu_intime).dt.total_seconds()/86400, (d.dischtime-d.icu_intime).dt.total_seconds()/86400)
d = d[d.t_end.notna() & (d.t_end>=0) & (d.t_end<=30)]

def km(df, tcol="t_end", ecol="died"):
    t = np.sort(df[tcol].values); n = len(df); at_risk = n; s = 1.0
    ts, ss = [0],[1]
    for u in np.unique(t):
        ev = ((df[tcol]==u) & (df[ecol]==1)).sum(); at_risk = (df[tcol]>=u).sum()
        if ev>0 and at_risk>0:
            s *= (1 - ev/at_risk); ts.append(u); ss.append(s)
    return np.array(ts), np.array(ss)

fig,ax = plt.subplots(figsize=(4.2,3.2))
for g,col,lab in [(1,"#d7191c","New-onset stroke"),(0,"#2c7fb8","Matched controls")]:
    sub = d[d.grp==g]
    ts,ss = km(sub)
    ax.step(ts, 1-ss, where="post", color=col, lw=1.5, label="%s (n=%d)"%(lab,len(sub)))
ax.set_xlabel("Days since ICU admission"); ax.set_ylabel("Cumulative mortality")
ax.set_xlim(0,30); ax.set_ylim(0,0.40); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(FIG+"/Fig4_cuminc.png", dpi=300); plt.close(fig)
print("图已生成:", sorted([f for f in os.listdir(FIG) if f.endswith('.png')]))
