# -*- coding: utf-8 -*-
"""B 路径定稿探针：影像锚定的「ICU 期间新发卒中」结局，并检验可预测性。"""
import duckdb, pandas as pd, re, warnings
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

BASE = r"."
NOTE = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
c = duckdb.connect()
c2 = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c2.execute("select stay_id, hadm_id, subject_id, icu_intime, icu_outtime from mimiciv_derived.icustay_detail where stay_id in ("
                 + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
c2.close()
tim["icu_intime"] = pd.to_datetime(tim["icu_intime"]); tim["icu_outtime"] = pd.to_datetime(tim["icu_outtime"])

ids = ",".join(str(int(x)) for x in base.subject_id.unique())
q = ("select subject_id, hadm_id, charttime, text from read_csv_auto('" + NOTE + "', sample_size=20000) "
     "where subject_id in (" + ids + ") and (lower(text) like '%ct head%' or lower(text) like '%mri brain%' "
     "or lower(text) like '%mr head%' or lower(text) like '%cta head%')")
df = c.execute(q).fetchdf()

STROKE = re.compile(r"(infarct|ischemi|hemorrhage|hematoma|subarachnoid|subdural|intraparenchymal|large vessel occlusion)", re.I)
ACUTE  = re.compile(r"(acute|new |interval development|evolving|recent)", re.I)
NEG    = re.compile(r"\b(no|not|without|negative|free of|absence|resolved|unchanged|stable|chronic|old|prior|previously|history of|known)\b", re.I)
ADVICE = re.compile(r"(would be|recommend|consider|suggest(?:ed)? (?:mri|ct)|if clinically|correlate|more sensitive|please note|contra-?indication|if there is)", re.I)

def classify(text):
    if not isinstance(text, str): return 0
    t = re.sub(r"\s+", " ", text)
    m = re.search(r"(FINDINGS|IMPRESSION) ?:", t, re.I)
    body = t[m.start():] if m else t
    for sent in re.split(r"(?<=[.;]) ", body):
        sm = STROKE.search(sent)
        if not sm or not ACUTE.search(sent) or ADVICE.search(sent): continue
        pos = sm.start()
        if NEG.search(sent[max(0,pos-60):pos]) or NEG.search(sent[:30]): continue
        if not ACUTE.search(sent[max(0,pos-25):pos]): continue
        return 1
    return 0

df["acute_stroke"] = df.text.map(classify)
df["charttime"] = pd.to_datetime(df["charttime"])
print("报告 %d，阳性 %d (%.1f%%)" % (len(df), df.acute_stroke.sum(), 100*df.acute_stroke.mean()))

# 只保留 ICU 期间（intime ~ outtime）的阳性报告
mm = df.merge(tim, on=["subject_id","hadm_id"], how="inner")
during = mm[(mm.acute_stroke==1) & (mm.charttime >= mm.icu_intime) & (mm.charttime <= mm.icu_outtime)]
print("ICU 期间阳性报告:", len(during), "| 涉及 stay:", during.stay_id.nunique())

base["cva_img"] = base.stay_id.isin(during.stay_id.unique()).astype(int)
print("影像锚定患病率: %.2f%% (%d/%d)" % (100*base.cva_img.mean(), base.cva_img.sum(), len(base)))

# 对比：ICD 口径 vs 影像口径
print("ICD 口径患病率: %.2f%%" % (100*base.cva.mean()))
ct = pd.crosstab(base.cva, base.cva_img, margins=True)
print(ct)

# 可预测性：用影像结局跑一次
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
X = base[F15].astype(float); y = base["cva_img"].astype(int)
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=42)
p = Pipeline([("imp",SimpleImputer(strategy="median")),
              ("clf",HistGradientBoostingClassifier(random_state=42,max_iter=300))]).fit(Xtr,ytr).predict_proba(Xte)[:,1]
print()
print("影像结局下，15 特征 AUROC = %.4f" % roc_auc_score(yte,p))
base[["stay_id","subject_id","hadm_id","cva","cva_img"]].to_parquet(BASE + "/data/outcome_imaging.parquet", index=False)
