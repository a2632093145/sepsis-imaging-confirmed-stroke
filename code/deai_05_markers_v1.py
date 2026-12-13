# -*- coding: utf-8 -*-
import os, re, subprocess
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
def dx(n):
    r = subprocess.run(["pandoc", os.path.join(BASE,n), "-t", "plain", "--wrap=none"], capture_output=True, text=True, encoding="utf-8")
    return r.stdout
docs = {"manuscript": dx("manuscript_v1_withfigs.docx"), "appendix": dx("appendix_v1.docx"), "cover": dx("cover_letter_v1.docx")}
markers = ["delve","moreover","furthermore","in conclusion","it is important to note","plays a crucial role","a testament to",
           "underscore","pivotal","robust","leverage","seamless","landscape","realm","shed light on","paramount","intricate",
           "not only","comprehensive understanding","multifaceted","navigate","tapestry"]
print("=== 套话命中 ===")
for k,v in docs.items():
    hits = {}
    for m in markers:
        c = len(re.findall(r"\b"+m+r"\b", v, re.I))
        if c: hits[m]=c
    print(f"{k}: {hits if hits else '无'}")
print()
print("=== 句首重复 ===")
for k,v in docs.items():
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", v) if len(s.split())>3]
    firsts = {}
    for s in sents:
        w = s.split()[0].capitalize()
        firsts[w] = firsts.get(w,0)+1
    top = sorted(firsts.items(), key=lambda x:-x[1])[:4]
    print(f"{k}: {top}")
