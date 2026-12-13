# -*- coding: utf-8 -*-
"""分类器精确率抽检：随机抽 40 条阳性报告，打印触发句供人工判读。"""
import duckdb, pandas as pd, re, random
BASE = r"."
NOTE = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
c = duckdb.connect()

STROKE = re.compile(r"(infarct|ischemi|hemorrhage|hematoma|subarachnoid|subdural|intraparenchymal|large vessel occlusion)", re.I)
ACUTE  = re.compile(r"(acute|new |interval development|evolving|recent)", re.I)
NEG    = re.compile(r"\b(no|not|without|negative|free of|absence|resolved|unchanged|stable|chronic|old|prior|previously|history of|known)\b", re.I)
ADVICE = re.compile(r"(would be|recommend|consider|suggest(?:ed)? (?:mri|ct)|if clinically|correlate|more sensitive|please note|contra-?indication|if there is)", re.I)

def trigger(text):
    if not isinstance(text, str): return None
    t = re.sub(r"\s+", " ", text)
    m = re.search(r"(FINDINGS|IMPRESSION) ?:", t, re.I)
    body = t[m.start():] if m else t
    for sent in re.split(r"(?<=[.;]) ", body):
        sm = STROKE.search(sent)
        if not sm or not ACUTE.search(sent) or ADVICE.search(sent): continue
        pos = sm.start()
        if NEG.search(sent[max(0,pos-60):pos]) or NEG.search(sent[:30]): continue
        if not ACUTE.search(sent[max(0,pos-25):pos]): continue
        return sent.strip()[:170]
    return None

# 从已存的阳性集合里抽（重算一次保证一致）
base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
ids = ",".join(str(int(x)) for x in base.subject_id.unique())
q = ("select subject_id, hadm_id, charttime, text from read_csv_auto('" + NOTE + "', sample_size=20000) "
     "where subject_id in (" + ids + ") and (lower(text) like '%ct head%' or lower(text) like '%mri brain%' "
     "or lower(text) like '%mr head%' or lower(text) like '%cta head%')")
df = c.execute(q).fetchdf()
df["trig"] = df.text.map(trigger)
pos = df[df.trig.notna()].reset_index(drop=True)
print("阳性报告总数:", len(pos))
random.seed(42)
samp = pos.sample(min(40, len(pos)), random_state=42)
for i, r in enumerate(samp.itertuples(), 1):
    print("[" + str(i) + "]", r.trig)
