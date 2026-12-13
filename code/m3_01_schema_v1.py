# -*- coding: utf-8 -*-
import duckdb, os
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/mimiciii"
print("目录:", os.listdir(B))
sub = B + "/mimiciii"
if os.path.exists(sub):
    print("子目录文件:", sorted(os.listdir(sub))[:40])
for cand in [B + "/mimiciii", B]:
    for t in ["patients","icustays","diagnoses_icd","labevents","chartevents","d_items","d_labitems"]:
        p = cand + "/" + t + ".parquet"
        if os.path.exists(p):
            n = c.execute("select count(*) from read_parquet('" + p + "')").fetchone()[0]
            print("  %-16s %10d  %s" % (t, n, p.replace(B,"")))
