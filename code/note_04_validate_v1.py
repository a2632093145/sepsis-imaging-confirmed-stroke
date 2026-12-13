# -*- coding: utf-8 -*-
"""校验分类器：把触发判定的原句打出来看真假。"""
import duckdb, pandas as pd, re
BASE = r"."
NOTE = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
c = duckdb.connect()
flag = pd.read_parquet(BASE + "/data/radiology_acute_stroke.parquet")
pos = flag[flag.acute_stroke==1].head(400)

ids = ",".join(str(int(x)) for x in pos.subject_id.unique())
q = ("select subject_id, hadm_id, charttime, text from read_csv_auto('" + NOTE + "', sample_size=20000) "
     "where subject_id in (" + ids + ") and (lower(text) like '%ct head%' or lower(text) like '%mri brain%' "
     "or lower(text) like '%mr head%' or lower(text) like '%cta head%')")
df = c.execute(q).fetchdf()

STROKE = re.compile(r"(infarctw*|ischemiw*|hemorrhage|hematoma|subarachnoid|subdural|intraparenchymal|large vessel occlusion)", re.I)
ACUTE  = re.compile(r"(acute|new|interval development|evolving|recent)", re.I)
NEG    = re.compile(r"(no |no evidence|without|negative for|free of|absence of|not |resolved|chronic|old |prior |unchanged)", re.I)

def trigger(text):
    m = re.search(r"(FINDINGS|IMPRESSION)\s*:", text or "", re.I)
    body = (text or "")[m.start():] if m else (text or "")
    for sent in re.split(r"(?<=[.;])\s+", body):
        if not STROKE.search(sent) or not ACUTE.search(sent): continue
        posn = STROKE.search(sent).start()
        window = sent[max(0,posn-70):posn]
        if NEG.search(window) or NEG.search(sent[:40]): continue
        return sent.strip()[:220]
    return None

print("=== 20 条被判定为「新发卒中」的触发句 ===")
k = 0
for r in df.itertuples():
    s = trigger(r.text)
    if s:
        print(f"  [{k}] {s}")
        k += 1
        if k >= 20: break
