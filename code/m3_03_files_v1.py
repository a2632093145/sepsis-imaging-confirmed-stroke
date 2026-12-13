# -*- coding: utf-8 -*-
import os
B = "data/mimiciv/mimic-SQL知识库/parquet/mimiciii/mimiciii"
files = [f for f in os.listdir(B) if not f.startswith("chartevents_")]
print("非 chartevents 文件:", sorted(files))
