# -*- coding: utf-8 -*-
import os
B = "<LOCAL_PATH>"
files = [f for f in os.listdir(B) if not f.startswith("chartevents_")]
print("非 chartevents 文件:", sorted(files))
