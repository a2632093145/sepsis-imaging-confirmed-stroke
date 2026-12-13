# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
p = "data/MIMIC-IV-Note-2.2-official/note/radiology.csv.gz"
print("=== 结构 ===")
print(c.execute("describe select * from read_csv_auto('" + p + "', sample_size=20000)").fetchdf())
print("=== 行数 ===")
print(c.execute("select count(*) from read_csv_auto('" + p + "', sample_size=20000)").fetchone())
print("=== note_type 分布 ===")
q = "select note_type, count(*) n from read_csv_auto('" + p + "', sample_size=20000) group by 1 order by n desc limit 20"
print(c.execute(q).fetchdf())
