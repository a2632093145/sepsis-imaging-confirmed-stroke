# -*- coding: utf-8 -*-
import os, re, json
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
targets = ["manuscript_v1.md", "appendix_v1.md", "cover_letter_v1.md", "repro/README.md"]
pat = re.compile(r"([A-Za-z]:[\\/][^\s)\]]+)|(/Users/|/home/[a-z]|fil<LOCAL_PATH>)", re.I)
for rel in targets:
    p = os.path.join(BASE, rel)
    if not os.path.exists(p): print("缺失", rel); continue
    hits = []
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        for m in pat.finditer(line):
            hits.append((i, m.group(0)[:60]))
    print(f"{rel}: 本机路径 {len(hits)} 处")
    for h in hits[:8]: print("   ", h)
