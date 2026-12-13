# -*- coding: utf-8 -*-
import os, re, json
os.environ['PYTHONIOENCODING']='utf-8'
p = r"<LOCAL_PATH>"
t = open(p, encoding="utf-8").read()

cjk = re.findall(r"[\u4e00-\u9fff]", t)
print("中文字符:", len(cjk))
lines = t.split("\n")
ph = [(i+1,l.strip()[:70]) for i,l in enumerate(lines) if re.search(r"\[待补|\[待确认|TODO|TBD|XXX|\[X\]", l)]
print("占位符行:", len(ph))
for x in ph: print("   ", x)

m = re.search(r"## Abstract\n(.*?)## Introduction", t, re.S)
body = re.sub(r"\*\*(Background|Methods|Results|Conclusions)\*\*", "", m.group(1)).split("**Keywords**")[0]
print("摘要词数:", len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.,-]*", body)))

refsec = t.split("## References")[1].split("## Declarations")[0]
refs = re.findall(r"^(\d+)\. ", refsec, re.M)
body_txt = t.split("## References")[0]
cites = sorted({int(x) for x in re.findall(r"\[(\d+(?:,\s*\d+)*)\]", body_txt) for x in re.split(r",\s*", x)})
print("参考文献条数:", len(refs), "| 正文引用编号:", cites)
print("引用但无文献:", [c for c in cites if c > len(refs)])
print("文献未被引用:", [i for i in range(1,len(refs)+1) if i not in cites])
print("总词数:", len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.,-]*", t)))
