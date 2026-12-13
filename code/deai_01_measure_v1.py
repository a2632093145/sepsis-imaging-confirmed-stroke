# -*- coding: utf-8 -*-
import os, re, statistics, json
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
t = open(BASE + "/manuscript_v1.md", encoding="utf-8").read()

# 只取散文正文（去掉表格、代码、标题行、引用块）
lines = [l for l in t.split("\n")
         if l.strip() and not l.startswith("#") and not l.startswith("|")
         and not l.startswith(">") and not l.startswith("**Figure") and not l.startswith("**Table")
         and not re.match(r"^\d+\.\s", l)]
body = " ".join(lines)
body = re.sub(r"\*\*", "", body)

sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.split()) > 3]
wl = [len(s.split()) for s in sents]
cv = statistics.pstdev(wl)/statistics.mean(wl) if wl else 0
paras = [p for p in body.split(".\n") if len(p.split()) > 20]
bcast = t.count("**")//2
print("句子数:", len(sents))
print("平均句长(词): %.1f" % statistics.mean(wl))
print("句长标准差: %.1f" % statistics.pstdev(wl))
print("**句长 CV**: %.3f  (>=1.0 轻度 / 0.8-1.0 中度 / <0.8 重度)" % cv)
print("最长句/最短句: %d / %d 词" % (max(wl), min(wl)))
print("加粗对数:", bcast, "| 正文字符:", len(t))
print()
# 常见 AI 套话
markers = ["delve","moreover","furthermore","in conclusion","it is important to note","plays a crucial role",
           "a testament to","underscore","pivotal","robust","leverage","seamless","landscape","realm",
           "not only .* but also","shed light on","in the realm of","paramount","intricate"]
hits = {}
for m in markers:
    c = len(re.findall(m, t, re.I))
    if c: hits[m] = c
print("套话命中:", json.dumps(hits, ensure_ascii=False))
# 句子长度分布
bins = {"<=15":0,"16-25":0,"26-35":0,"36-50":0,">50":0}
for w in wl:
    if w<=15: bins["<=15"]+=1
    elif w<=25: bins["16-25"]+=1
    elif w<=35: bins["26-35"]+=1
    elif w<=50: bins["36-50"]+=1
    else: bins[">50"]+=1
print("句长分布:", json.dumps(bins))
