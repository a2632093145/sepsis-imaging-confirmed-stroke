# -*- coding: utf-8 -*-
"""生成对外可发的复现包：本机绝对路径替换为环境变量（仓库内脚本不动，A5 仍可跑）。"""
import os, re, shutil, zipfile
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(BASE, "_pkg_stage")
if os.path.exists(STAGE): shutil.rmtree(STAGE)
os.makedirs(STAGE)

def sanitize(text):
    text = text.replace(chr(34) + "." + chr(34), chr(34) + "." + chr(34))
    text = re.sub(r'[A-Za-z]:[/\\\\][^\"' + chr(39) + '\n)]*', '<LOCAL_PATH>', text)
    return text

copied = 0; changed = 0
for root, dirs, files in os.walk(os.path.join(BASE, "code")):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for f in files:
        if not f.endswith((".py", ".R")): continue
        src = os.path.join(root, f)
        dst = os.path.join(STAGE, os.path.relpath(src, BASE))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        t = open(src, encoding="utf-8", errors="ignore").read()
        t2 = sanitize(t)
        if t2 != t: changed += 1
        open(dst, "w", encoding="utf-8").write(t2)
        copied += 1
for rel in ["repro/README.md", "repro/requirements.txt", "repro/MANIFEST.csv", "results/14_Table1_stroke.csv", "results/15_Table2.csv"]:
    s = os.path.join(BASE, rel)
    if os.path.exists(s):
        d = os.path.join(STAGE, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy(s, d)
out = os.path.join(BASE, "repro_pkg_v2.zip")
if os.path.exists(out): os.remove(out)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(STAGE):
        for f in files:
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, STAGE))
print("scripts=%d changed=%d zip=%d" % (copied, changed, os.path.getsize(out)))