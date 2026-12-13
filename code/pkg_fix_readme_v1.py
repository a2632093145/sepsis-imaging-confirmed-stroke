# -*- coding: utf-8 -*-
import os, re
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(BASE, "_pkg_stage", "repro", "README.md")
t = open(p, encoding="utf-8").read()
t = re.sub(r"`[A-Za-z]:[^`]*`", "`<your local path>`", t)
t = re.sub(r"`<LOCAL_PATH>", "`<your local path>`", t)
open(p, "w", encoding="utf-8").write(t)
print("README 已脱敏")