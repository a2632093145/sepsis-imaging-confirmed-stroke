# -*- coding: utf-8 -*-
import os
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
targets = ["manuscript_v1.md", "appendix_v1.md", "cover_letter_v1.md", "repro/README.md"]
needles = ["<LOCAL_PATH>", "<LOCAL_PATH>", "<LOCAL_PATH>", "<LOCAL_PATH>", "<LOCAL_PATH>", "<LOCAL_PATH>", "/Users/", "/home/", "fil<LOCAL_PATH>"]
for rel in targets:
    p = os.path.join(BASE, rel)
    if not os.path.exists(p):
        print("缺失:", rel); continue
    total = 0
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        for n in needles:
            if n in line:
                total += 1
                print("  %s:%d  %s  ->  %s" % (rel, i, n, line.strip()[:90]))
                break
    print("%s: 命中 %d 行" % (rel, total))
