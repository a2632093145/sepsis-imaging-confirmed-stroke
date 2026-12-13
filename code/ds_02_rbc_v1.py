# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
rows = c.execute("""
select table_name, column_name from duckdb_columns()
where lower(column_name) like '%rbc%' or lower(column_name) like '%red_blood%'
order by 1,2
""").fetchall()
for r in rows[:20]: print("  ", r)
print()
cols = [r[0] for r in c.execute("describe mimiciv_derived.complete_blood_count").fetchall()]
print("complete_blood_count:", cols)
c.close()
