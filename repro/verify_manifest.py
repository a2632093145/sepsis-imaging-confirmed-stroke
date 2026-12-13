# -*- coding: utf-8 -*-
"""校验 MANIFEST：文件存在性、大小、sha256；报告缺失与漂移。"""
import os, csv, hashlib, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
man = os.path.join(BASE, "repro", "MANIFEST.csv")
rows = list(csv.DictReader(open(man, encoding="utf-8-sig")))
missing, size_bad, hash_bad = [], [], []
for r in rows:
    p = os.path.join(BASE, r["path"].replace("/", os.sep))
    if not os.path.exists(p):
        missing.append(r["path"]); continue
    if os.path.getsize(p) != int(r["bytes"]):
        size_bad.append(r["path"]); continue
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != r["sha256"]:
        hash_bad.append(r["path"])
print("条目 %d | 缺失 %d | 大小不符 %d | 哈希不符 %d" % (len(rows), len(missing), len(size_bad), len(hash_bad)))
for group, items in [("缺失", missing), ("大小不符", size_bad), ("哈希不符", hash_bad)]:
    for i in items[:10]: print("  [%s] %s" % (group, i))
ok = not (missing or size_bad or hash_bad)
print("VERDICT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
