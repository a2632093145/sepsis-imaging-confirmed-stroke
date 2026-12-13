# -*- coding: utf-8 -*-
import os, re, statistics, subprocess
os.environ['PYTHONIOENCODING']='utf-8'
BASE = r"."
# docx 转文本用 pandoc
def docx_text(name):
    out = subprocess.run(["pandoc", os.path.join(BASE,name), "-t", "plain", "--wrap=none"],
                         capture_output=True, text=True, encoding="utf-8")
    return out.stdout
files = {
 "manuscript_v1.md": open(os.path.join(BASE,"manuscript_v1.md"),encoding="utf-8").read(),
 "manuscript_v1_withfigs.docx(转文本)": docx_text("manuscript_v1_withfigs.docx"),
 "appendix_v1.docx(转文本)": docx_text("appendix_v1.docx"),
 "cover_letter_v1.docx(转文本)": docx_text("cover_letter_v1.docx"),
}
needles = ["<LOCAL_PATH>","<LOCAL_PATH>","<LOCAL_PATH>","<LOCAL_PATH>","<LOCAL_PATH>","/Users/","/home/","fil<LOCAL_PATH>","<LOCAL_PATH>"]
print("=== 本机路径扫描 ===")
for name, txt in files.items():
    hits = []
    for ln in txt.split("\n"):
        for n in needles:
            if n in ln:
                hits.append((n, ln.strip()[:90])); break
    print(f"{name}: {len(hits)} 处")
    for h in hits[:5]: print("   ", h)
print()
print("=== 英文去AI味读数 ===")
for name, txt in files.items():
    body = " ".join([l for l in txt.split("\n") if l.strip() and not l.startswith("|") and not l.startswith("#")])
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.split())>3]
    if not sents: continue
    wl = [len(s.split()) for s in sents]
    cv = statistics.pstdev(wl)/statistics.mean(wl)
    print(f"{name}: 句数={len(sents)} 均长={statistics.mean(wl):.1f} CV={cv:.3f}")
