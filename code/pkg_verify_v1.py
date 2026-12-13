# -*- coding: utf-8 -*-
import os, re, zipfile, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
z = zipfile.ZipFile(os.path.join(BASE, "repro_pkg_v2.zip"))
pat = re.compile(r"[A-Za-z]:[/\\\\]")
bad = []
for name in z.namelist():
    if not name.endswith((".py", ".R", ".md", ".txt", ".csv")): continue
    for i, line in enumerate(z.read(name).decode("utf-8", "ignore").split(chr(10)), 1):
        if pat.search(line): bad.append((name, i, line.strip()[:80]))
print("残留本机路径:", len(bad))
for b in bad[:10]: print("  ", b)
sys.exit(1 if bad else 0)