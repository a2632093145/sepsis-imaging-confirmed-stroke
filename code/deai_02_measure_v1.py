# -*- coding: utf-8 -*-
import os, re, statistics, json
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
t = open(BASE + "/manuscript_v1.md", encoding="utf-8").read()
# 取正文散文段（去掉表格/标题/列表/图注）
blocks = []
for b in t.split("\n\n"):
    s = b.strip()
    if not s or s.startswith("#") or s.startswith("|") or s.startswith(">") or s.startswith("**Figure"): continue
    if re.match(r"^\d+\.\s", s): continue
    if len(s.split()) < 15: continue
    blocks.append(s)
wc = [len(b.split()) for b in blocks]
print("散文段数:", len(blocks))
print("段长 mean=%.1f sd=%.1f CV=%.3f" % (statistics.mean(wc), statistics.pstdev(wc), statistics.pstdev(wc)/statistics.mean(wc)))
print("段长分布:", sorted(wc))
print()
# 三段式列举（A, B, and C）
tri = re.findall(r"\b\w+, \w+,? and \w+\b", " ".join(blocks))
print("三元列举出现:", len(tri))
for x in tri[:8]: print("   ", x)
print()
# 段末总结句候选（以 Thus/Therefore/In summary/Overall/Together 开头）
ends = [b.rstrip().split(". ")[-1][:90] for b in blocks]
summ = [e for e in ends if re.match(r"^(Thus|Therefore|In summary|Overall|Together|In conclusion|Taken together)", e)]
print("段末总结句:", len(summ))
for s in summ[:6]: print("   ", s)
