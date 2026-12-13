# Reproducibility package

**Manuscript:** Administrative coding substantially overestimates incident stroke in sepsis: a measurement-validity study using 18,568 head imaging reports

**Built:** 2026-12-13 (v3, cleaned)

## Contents

| Path | Content |
|---|---|
| `code/` | 91 analysis scripts (Python 3.12; one independent R cross-check) |
| `figures/` | Figure 1-3 and Supplementary Figure S1 (PNG) |
| `results/` | Table 1 and Table 2 source data (aggregate counts only) |
| `repro/` | `MANIFEST.csv`, `verify_manifest.py`, `requirements.txt` |

## Data access

No patient-level data are redistributed here. All sources require credentialed PhysioNet access:

| Source | URL |
|---|---|
| MIMIC-IV 3.1 | https://physionet.org/content/mimiciv/3.1/ |
| MIMIC-IV-Note 2.2 (radiology reports) | https://physionet.org/content/mimic-iv-note/2.2/ |
| eICU-CRD 2.0 | https://physionet.org/content/eicu-crd/2.0/ |

## Data layout expected by the scripts

Paths in `code/` are relative: run the scripts from a data root that contains the following tree.

| Path used in code | Must contain |
|---|---|
| `data/mimiciv/3.1/...` | MIMIC-IV 3.1 tables (hosp/, icu/) from your credentialed download |
| `data/mimic-iv-note/2.2/...` | Radiology report tables |
| `data/eicu-crd/2.0/...` | eICU-CRD 2.0 tables |
| `data/mimic-code-build/mimiciv_concepts.duckdb` | DuckDB concepts database built from the MIMIC Code Repository concept SQL |

The concepts database is built from the official MIMIC Code Repository (https://github.com/MIT-LCP/mimic-code)
against your own credentialed copy of MIMIC-IV; the build scripts in `code/cohort_00_schema*.py` document the
tables used.

## Environment

Python 3.12; `pip install -r repro/requirements.txt`; random seed 42 throughout.

## Run order

```
python code/cohort_01_staged_v1.py      # staged cohort counts (MIMIC-IV)
python code/cohort_10_matrix_v1.py      # incidence under alternative code definitions
python code/note_05_classify_v4.py      # radiology report classifier
python code/note_06_final_v1.py         # imaging-anchored outcome
python code/psm_01_v1.py                # propensity-score matching
python code/lm_01_landmark_v1.py        # 7-day landmark analysis
python code/psm_02_sensitivity_v1.py    # ICD sensitivity + eICU replication
python code/pivot_03_models_v1.py       # six algorithms (Appendix A)
python code/pivot_04_ext_eicu_v1.py     # external validation in eICU-CRD
python code/tab_01_stroke_v1.py         # Table 1
python code/tab_02_effects_v1.py        # Table 2
python code/fig_01_main_v1.py           # Figure 1
python code/fig_02_ab_v1.py             # Figure 2
python code/fig_03_landmark_v1.py       # Figure 3
python repro/verify_manifest.py         # integrity check
```

## Integrity

`repro/MANIFEST.csv` records the relative path, byte size and SHA-256 of every file in this package.

```
python repro/verify_manifest.py
# expected: 缺失 0 | 大小不符 0 | 哈希不符 0 / VERDICT: PASS (exit 0)
```

## Omitted from this package

Manuscript-quality-control helpers (CJK/placeholder scanners, figure-path checkers, AI-tone measurement) recorded
paths inside the authors' own project tree and are not part of the analysis pipeline; they are not shipped.

## Known limitations

1. The radiology classifier is rule-based and was audited against a random sample of 30 reports (approximately 83% positive predictive value); no full manual adjudication was performed.
2. The eICU-CRD exposure is anchored to diagnosis offset rather than to imaging, so the two databases do not share an identical exposure definition.
3. Only aggregate counts are released; reproducing patient-level analyses requires credentialed access to the source databases.

## Code availability

The same code is openly available at https://github.com/a2632093145/sepsis-imaging-confirmed-stroke

## Contact

Hongyi Yao, MD - Department of Critical Care Medicine, Affiliated Nanhua Hospital, University of South China - 2013030001@usc.edu.cn