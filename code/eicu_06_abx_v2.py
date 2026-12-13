# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect()
B = "data/mimiciv/mimic-SQL知识库/parquet/eicu_crd/eicu_crd"
P = B + "/medication.parquet"
q = ("select count(distinct patientunitstayid) n from read_parquet('" + P + "') where "
     "lower(drugname) similar to '.*(vancomycin|piperacillin|cefepime|ceftriaxone|meropenem|levofloxacin|ciprofloxacin|"
     "metronidazole|ampicillin|azithromycin|clindamycin|linezolid|daptomycin|cefazolin|cefuroxime|oxacillin|nafcillin|"
     "gentamicin|tobramycin|amikacin|ertapenem|imipenem|doxycycline|tigecycline|colistin|bactrim|sulfamethoxazole).*'")
print("用药表抗生素覆盖 stays:", c.execute(q).fetchone()[0])
q2 = "select count(distinct patientunitstayid) n from read_parquet('" + P + "')"
print("用药表总覆盖 stays:", c.execute(q2).fetchone()[0])
q3 = ("select drugname, count(*) n from read_parquet('" + P + "') where lower(drugname) like '%cillin%' or lower(drugname) like '%cef%' "
      "group by 1 order by n desc limit 8")
print(c.execute(q3).fetchdf())
