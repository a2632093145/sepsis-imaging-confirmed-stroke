# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
print("=== medication 列 ===")
print([r[0] for r in c.execute("describe select * from read_parquet('" + B + "/medication.parquet') limit 1").fetchall()])
print()
q = ("select count(distinct patientunitstayid) n from read_parquet('" + B + "/medication.parquet') "
     "where lower(drughighlevelclass) like '%antibacter%' or lower(drugname) like '%cillin%' "
     "or lower(drugname) like '%cef%' or lower(drugname) like '%micin%' or lower(drugname) like '%floxacin%' "
     "or lower(drugname) like '%vancomycin%' or lower(drugname) like '%metronidazole%' or lower(drugname) like '%carbapenem%' "
     "or lower(drughighlevelclass) like '%anti-infect%'")
print("用药表抗生素覆盖 stays:", c.execute(q).fetchone()[0])
q2 = ("select drughighlevelclass, count(distinct patientunitstayid) n from read_parquet('" + B + "/medication.parquet') "
      "where lower(drughighlevelclass) like '%anti%' group by 1 order by n desc limit 6")
print(c.execute(q2).fetchdf())
