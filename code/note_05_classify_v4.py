# -*- coding: utf-8 -*-
import duckdb, pandas as pd, re
BASE = r"."
NOTE = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
c = duckdb.connect()

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")[["subject_id","hadm_id","stay_id"]]
ids = ",".join(str(int(x)) for x in base.subject_id.unique())
c2 = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
tim = c2.execute("select stay_id, hadm_id, subject_id, icu_intime from mimiciv_derived.icustay_detail where stay_id in (" + ",".join(str(int(x)) for x in base.stay_id.unique()) + ")").fetchdf()
c2.close()
coh = base.merge(tim[["stay_id","icu_intime"]], on="stay_id", how="left")
print("队列:", len(coh))

q = ("select subject_id, hadm_id, charttime, text from read_csv_auto('" + NOTE + "', sample_size=20000) "
     "where subject_id in (" + ids + ") and (lower(text) like '%ct head%' or lower(text) like '%mri brain%' "
     "or lower(text) like '%mr head%' or lower(text) like '%cta head%')")
df = c.execute(q).fetchdf()
print("头颅影像报告:", len(df))

STROKE = re.compile(r"(infarct|ischemi|hemorrhage|hematoma|subarachnoid|subdural|intraparenchymal|large vessel occlusion)", re.I)
ACUTE  = re.compile(r"(acute|new |interval development|evolving|recent)", re.I)
NEG    = re.compile(r"\b(no|not|without|negative|free of|absence|resolved|unchanged|stable|chronic|old|prior|previously|history of|known)\b", re.I)
ADVICE = re.compile(r"(would be|recommend|consider|suggest(?:ed)? (?:mri|ct)|if clinically|correlate)", re.I)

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

def trigger(text):
    t = re.sub(r"\s+", " ", text or "")
    m = re.search(r"(FINDINGS|IMPRESSION) ?:", t, re.I)
    body = t[m.start():] if m else t
    for sent in re.split(r"(?<=[.;]) ", body):
        sm = STROKE.search(sent)
        if not sm or not ACUTE.search(sent) or ADVICE.search(sent): continue
        pos = sm.start()
        if NEG.search(sent[max(0,pos-60):pos]) or NEG.search(sent[:30]): continue
        if not ACUTE.search(sent[max(0,pos-25):pos]): continue
        return sent.strip()[:190]
    return None

df["acute_stroke"] = df.text.map(classify)
print("判定新发卒中/出血报告:", int(df.acute_stroke.sum()), "(%.1f%%)" % (100*df.acute_stroke.mean()))
print("涉及患者:", df[df.acute_stroke==1].subject_id.nunique())

df["charttime"] = pd.to_datetime(df["charttime"])
coh["icu_intime"] = pd.to_datetime(coh["icu_intime"])
mm = df.merge(coh[["subject_id","hadm_id","stay_id","icu_intime"]], on=["subject_id","hadm_id"], how="inner")
after = mm[(mm.acute_stroke==1) & (mm.charttime >= mm.icu_intime)]
print("ICU 入科后新发卒中: 报告", len(after), "| stay", after.stay_id.nunique(),
      "| 占队列 %.2f%%" % (100*after.stay_id.nunique()/len(coh)))
before = mm[(mm.acute_stroke==1) & (mm.charttime < mm.icu_intime)]
print("ICU 入科前已有: stay", before.stay_id.nunique())

df[["subject_id","hadm_id","charttime","acute_stroke"]].to_parquet(BASE + "/data/radiology_acute_stroke_v2.parquet", index=False)
print()
print("=== 抽样 12 条触发句 ===")
k=0
for r in df[df.acute_stroke==1].itertuples():
    s = trigger(r.text)
    if s:
        print(" -", s); k+=1
        if k>=12: break