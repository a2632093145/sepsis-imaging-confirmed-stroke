# -*- coding: utf-8 -*-
"""分类器 v3：加严排除（不确定/建议/旧灶/术后），并重新抽检。"""
import duckdb, pandas as pd, re
BASE = r"."
NOTE = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
c = duckdb.connect()

STROKE = re.compile(r"(infarct|ischemi|hemorrhage|hematoma|subarachnoid|subdural|intraparenchymal|large vessel occlusion)", re.I)
ACUTE  = re.compile(r"(acute|new |interval development|evolving|recent)", re.I)
NEG    = re.compile(r"\b(no|not|without|negative|free of|absence|resolved|unchanged|stable|chronic|old|prior|previously|history of|known)\b", re.I)
EXCL   = re.compile(r"(would be|recommend|consider|suggest(?:ed)? (?:mri|ct)|if clinically|correlate|more sensitive|please note|contra-?indication|if there is|cannot be (?:ruled out|excluded)|limited sensitivity|may be (?:performed|obtained)|evaluat\w+ for|assessment for|encephalomalacia|postsurgical|evacuation|non acute|non-acute|not definite|unlikely)", re.I)

def trigger(text):
    if not isinstance(text, str): return None
    t = re.sub(r"\s+", " ", text)
    m = re.search(r"(FINDINGS|IMPRESSION) ?:", t, re.I)
    body = t[m.start():] if m else t
    for sent in re.split(r"(?<=[.;]) ", body):
        sm = STROKE.search(sent)
        if not sm or not ACUTE.search(sent) or EXCL.search(sent): continue
        pos = sm.start()
        if NEG.search(sent[max(0,pos-60):pos]) or NEG.search(sent[:30]): continue
        if not ACUTE.search(sent[max(0,pos-25):pos]): continue
        return sent.strip()[:170]
    return None

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
ids = ",".join(str(int(x)) for x in base.subject_id.unique())
q = ("select subject_id, hadm_id, charttime, text from read_csv_auto('" + NOTE + "', sample_size=20000) "
     "where subject_id in (" + ids + ") and (lower(text) like '%ct head%' or lower(text) like '%mri brain%' "
     "or lower(text) like '%mr head%' or lower(text) like '%cta head%')")
df = c.execute(q).fetchdf()
df["trig"] = df.text.map(trigger)
pos = df[df.trig.notna()].reset_index(drop=True)
print("阳性报告:", len(pos), "(%.1f%%)" % (100*len(pos)/len(df)))
print()
samp = pos.sample(30, random_state=7)
for i, r in enumerate(samp.itertuples(), 1):
    print("[" + str(i) + "]", r.trig)
df[["subject_id","hadm_id","charttime","trig"]].to_parquet(BASE + "/data/radiology_pos_v3.parquet", index=False)
