# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
p = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
q = """select note_id, hadm_id, charttime, substr(text,1,600) t
from read_csv_auto('""" + p + """', sample_size=20000)
where lower(text) like '%ct head%' limit 3"""
for r in c.execute(q).fetchall():
    print("="*70)
    print(r[0], "| hadm", r[1], "|", r[2])
    print(r[3].replace("\n"," | ")[:600])
