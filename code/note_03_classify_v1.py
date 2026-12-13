# -*- coding: utf-8 -*-
"""探针：能否从放射科报告稳定抽出「新发卒中」及其时间戳。"""
import duckdb, pandas as pd, re, json

BASE = r"."
NOTE = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
c = duckdb.connect()

coh = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")[["subject_id","hadm_id","stay_id"]]
ids = ",".join(str(int(x)) for x in coh.subject_id.unique())
print("队列患者数:", coh.subject_id.nunique())

# 只取队列患者的头颅影像报告
q = """
select subject_id, hadm_id, charttime, text
from read_csv_auto('""" + NOTE + """', sample_size=20000)
where subject_id in (""" + ids + """)
  and (lower(text) like '%ct head%' or lower(text) like '%mri brain%'
       or lower(text) like '%mr head%' or lower(text) like '%cta head%')
"""
df = c.execute(q).fetchdf()
print("头颅影像报告数:", len(df))

# 句子级判定 + 否定窗口
STROKE = re.compile(r"(infarctw*|ischemiw*|hemorrhage|hematoma|subarachnoid|subdural|intraparenchymal|large vessel occlusion)", re.I)
ACUTE  = re.compile(r"(acute|new|interval development|evolving|recent)", re.I)
NEG    = re.compile(r"(no |no evidence|without|negative for|free of|absence of|not |resolved|chronic|old |prior |unchanged)", re.I)

def classify(text):
    if not isinstance(text, str): return 0
    body = text
    m = re.search(r"(FINDINGS|IMPRESSION)\s*:", body, re.I)
    if m: body = body[m.start():]
    for sent in re.split(r"(?<=[.;])\s+", body):
        if not STROKE.search(sent): continue
        if not ACUTE.search(sent): continue
        # 在病灶词前 60 字内找否定词
        pos = STROKE.search(sent).start()
        window = sent[max(0,pos-70):pos]
        if NEG.search(window): continue
        if NEG.search(sent[:40]): continue
        return 1
    return 0

df["acute_stroke"] = df.text.map(classify)
print("判定为新发卒中/出血的报告:", int(df.acute_stroke.sum()))
print("涉及患者数:", df[df.acute_stroke==1].subject_id.nunique())

df[["subject_id","hadm_id","charttime","acute_stroke"]].to_parquet(BASE + "/data/radiology_acute_stroke.parquet", index=False)
print("已存 radiology_acute_stroke.parquet")
