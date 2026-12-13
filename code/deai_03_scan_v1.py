# -*- coding: utf-8 -*-
import os, re
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
t = open(BASE + "/manuscript_v1.md", encoding="utf-8").read()
body = t.split("## Declarations")[0]
pats = [
 ("robust", r"[^.]*\brobust\b[^.]*\."),
 ("nominalization", r"[^.]*\b(utilization|implementation|characterization|assessment of|evaluation of)\b[^.]*\."),
 ("empty transition", r"[^.]*\b(Moreover|Furthermore|Additionally|In addition,)\b[^.]*\."),
]
for name, pat in pats:
    ms = re.findall(pat, body, re.I)
    print("==", name, len(ms))
    for m in ms[:4]: print("   ", re.sub(r"\s+"," ",m).strip()[:180])
