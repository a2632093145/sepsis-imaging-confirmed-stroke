# Administrative coding substantially overestimates incident stroke in sepsis

Analysis code and summary outputs for the measurement-validity study:

> **Administrative coding substantially overestimates incident stroke in sepsis: a measurement-validity study using 18,568 head imaging reports**
> Xinyun Yi, Yufeng Tian, Jiangbo Xiao, Yixin Zhong, Shuailong Huang, Yazhen Li, Hongyi Yao, Chengjian He, Furong Liu

## What is in this repository

| Path | Content |
|---|---|
| `code/` | Analysis scripts (Python 3.12; one independent R cross-check) |
| `figures/` | Figure 1-3 and Supplementary Figure S1 (PNG) |
| `results/` | Table 1 and Table 2 source data (aggregate counts only) |
| `repro/` | `MANIFEST.csv`, `verify_manifest.py`, `requirements.txt` |

## Data access

No patient-level data are redistributed here. All three sources require credentialed PhysioNet access:

| Source | URL |
|---|---|
| MIMIC-IV 3.1 | https://physionet.org/content/mimiciv/3.1/ |
| MIMIC-IV-Note 2.2 (radiology reports) | https://physionet.org/content/mimic-iv-note/2.2/ |
| eICU-CRD 2.0 | https://physionet.org/content/eicu-crd/2.0/ |

Each requires completion of a credentialed data use agreement and the CITI data-privacy training.

## Environment

Python 3.12. `pip install -r repro/requirements.txt`. Random seed 42 throughout.

## Run order

| Step | Script | Purpose |
|---|---|---|
| 1 | `code/cohort_01_staged_v1.py` | Staged cohort counts (MIMIC-IV) |
| 1 | `code/cohort_10_matrix_v1.py` | Incidence under alternative code definitions |
| 1 | `code/note_05_classify_v4.py` | Rule-based classification of radiology reports |
| 1 | `code/note_06_final_v1.py` | Imaging-anchored outcome construction |
| 2 | `code/psm_01_v1.py` | Propensity-score matching and in-hospital mortality |
| 2 | `code/lm_01_landmark_v1.py` | 7-day landmark analysis (immortal-time-bias control) |
| 2 | `code/psm_02_sensitivity_v1.py` | ICD-based sensitivity analysis and eICU replication |
| 3 | `code/pivot_03_models_v1.py` | Six-algorithm prediction model (Appendix A) |
| 3 | `code/pivot_04_ext_eicu_v1.py` | External validation in eICU-CRD |
| 4 | `code/tab_01_stroke_v1.py`, `code/tab_02_effects_v1.py` | Tables 1 and 2 |
| 4 | `code/fig_01_main_v1.py`, `code/fig_02_ab_v1.py`, `code/fig_03_landmark_v1.py` | Figures 1-3 |
| 5 | `repro/verify_manifest.py` | Integrity check of the archived package |

Scripts read the credentialed databases from paths configured near the top of each file;
point those at your own PhysioNet download before rerunning.

## Integrity

`repro/MANIFEST.csv` records the relative path, byte size and SHA-256 of every file in this
repository. Check it with:

```bash
python repro/verify_manifest.py
# expected: VERDICT: PASS (exit 0)
```

## Known limitations

1. The radiology classifier is rule-based and was audited against a random sample of 30 reports
   (approximately 83% positive predictive value); no full manual adjudication was performed.
2. The eICU-CRD exposure is anchored to diagnosis offset rather than to imaging, so the two
   databases do not share an identical exposure definition.
3. Only aggregate counts are released here; reproducing the patient-level analyses requires
   credentialed access to the source databases.

## Contact

Hongyi Yao, MD - Department of Critical Care Medicine, Affiliated Nanhua Hospital, University of South China - 2013030001@usc.edu.cn