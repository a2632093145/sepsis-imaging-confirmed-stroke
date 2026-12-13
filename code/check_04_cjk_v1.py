# -*- coding: utf-8 -*-
import os, re
os.environ['PYTHONIOENCODING']='utf-8'
p = r"<LOCAL_PATH>"
lines = open(p, encoding="utf-8").read().split("\n")
for i,l in enumerate(lines,1):
    if re.search(r"[\u4e00-\u9fff]", l):
        print(i, "|", l[:150])
