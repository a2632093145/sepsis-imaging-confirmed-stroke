# -*- coding: utf-8 -*-
import re
p = r"<LOCAL_PATH>"
s = open(p, encoding="utf-8").read()
s = s.replace("mimiciv_hosp.complete_blood_count", "mimiciv_derived.complete_blood_count")
open(r"<LOCAL_PATH>", "w", encoding="utf-8").write(s)
print("已生成 v2")
