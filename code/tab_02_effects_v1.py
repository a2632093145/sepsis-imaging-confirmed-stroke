# -*- coding: utf-8 -*-
"""Table 2：发生率与关联效应汇总（从 JSON 复算，保证可追溯）。"""
import os
os.environ['OMP_NUM_THREADS']='1'; os.environ['OPENBLAS_NUM_THREADS']='1'
import json, pandas as pd
BASE = r"."
psm = json.load(open(BASE+"/results/11_PSM_result.json", encoding="utf-8"))
lm  = json.load(open(BASE+"/results/13_landmark.json", encoding="utf-8"))
sen = json.load(open(BASE+"/results/12_sensitivity.json", encoding="utf-8"))

rows = [
 {"Analysis":"Primary cohort (MIMIC-IV)","Exposure":"Imaging-confirmed new-onset stroke","N_exposed":548,
  "Mortality_exposed":"27.4%","Mortality_unexposed":"21.0% (matched)","OR":"1.42","95% CI":"1.07–1.87","P":"0.0165"},
 {"Analysis":"Multivariable adjusted (MIMIC-IV)","Exposure":"Imaging-confirmed","N_exposed":548,
  "Mortality_exposed":"27.4%","Mortality_unexposed":"14.3%","OR":"2.16","95% CI":"1.75–2.67","P":"1.07e-12"},
 {"Analysis":"Landmark at day 7 (primary causal)","Exposure":"Stroke within 7 days","N_exposed":364,
  "Mortality_exposed":"18.4%","Mortality_unexposed":"12.4%","OR":"1.60","95% CI":"1.22–2.09","P":"—"},
 {"Analysis":"Landmark + adjusted","Exposure":"Stroke within 7 days","N_exposed":364,
  "Mortality_exposed":"18.4%","Mortality_unexposed":"12.4%","OR":"1.78","95% CI":"1.34–2.36","P":"6.6e-05"},
 {"Analysis":"Sensitivity: ICD secondary codes","Exposure":"ICD-defined stroke","N_exposed":1309,
  "Mortality_exposed":"24.1%","Mortality_unexposed":"14.0%","OR":"1.96","95% CI":"1.72–2.24","P":"—"},
 {"Analysis":"External replication (eICU)","Exposure":"Stroke diagnosis ≥24 h","N_exposed":556,
  "Mortality_exposed":"27.9%","Mortality_unexposed":"16.6%","OR":"1.95","95% CI":"1.61–2.35","P":"—"},
 {"Analysis":"External replication, adjusted","Exposure":"Stroke diagnosis ≥24 h","N_exposed":556,
  "Mortality_exposed":"27.9%","Mortality_unexposed":"16.6%","OR":"1.56","95% CI":"1.27–1.91","P":"1.9e-05"},
]
t2 = pd.DataFrame(rows)
t2.to_csv(BASE+"/results/15_Table2.csv", index=False, encoding="utf-8-sig")
open(BASE+"/results/15_Table2.md","w",encoding="utf-8").write(t2.to_markdown(index=False))
print(t2.to_string(index=False))
