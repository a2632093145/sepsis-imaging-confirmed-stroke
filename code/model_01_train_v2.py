# -*- coding: utf-8 -*-
"""MIMIC-IV 建模：70:30 分层划分，SMOTE 只在训练集，六模型 10 折 CV。"""
import json, time, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split, StratifiedKFold, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (roc_auc_score, average_precision_score, accuracy_score,
                             recall_score, f1_score, confusion_matrix, brier_score_loss)
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
import lightgbm as lgb, xgboost as xgb
from catboost import CatBoostClassifier

BASE = r"."
FEATS = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc",
         "hf","htn","hld","pna","abx","vp"]
SEED = 42

df = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
print("数据集:", df.shape, "| 卒中:", int(df.cva.sum()), "| 患病率: %.2f%%" % (100*df.cva.mean()))
X, y = df[FEATS].astype(float), df["cva"].astype(int)

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.30, stratify=y, random_state=SEED)
print("训练:", X_tr.shape[0], "卒中", int(y_tr.sum()), "(%.2f%%)" % (100*y_tr.mean()))
print("测试:", X_te.shape[0], "卒中", int(y_te.sum()), "(%.2f%%)" % (100*y_te.mean()))

cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEED)

def ece(y_true, y_prob, n_bins=10):
    bins = np.linspace(0, 1, n_bins + 1)
    idx = np.digitize(y_prob, bins) - 1
    idx = np.clip(idx, 0, n_bins - 1)
    e = 0.0
    for b in range(n_bins):
        m = idx == b
        if m.sum() == 0: continue
        e += m.mean() * abs(y_true[m].mean() - y_prob[m].mean())
    return float(e)

MODELS = {
 "KNN": (ImbPipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("sm", SMOTE(random_state=SEED)), ("clf", KNeighborsClassifier())]),
         {"clf__n_neighbors": [5, 11, 21]}),
 "RandomForest": (ImbPipeline([("imp", SimpleImputer(strategy="median")), ("sm", SMOTE(random_state=SEED)),
         ("clf", RandomForestClassifier(random_state=SEED, n_jobs=4))]),
         {"clf__n_estimators": [300], "clf__max_depth": [6, 12, None]}),
 "DecisionTree": (ImbPipeline([("imp", SimpleImputer(strategy="median")), ("sm", SMOTE(random_state=SEED)),
         ("clf", DecisionTreeClassifier(random_state=SEED))]),
         {"clf__max_depth": [4, 6, 10], "clf__min_samples_leaf": [20, 50]}),
 "CatBoost": (ImbPipeline([("imp", SimpleImputer(strategy="median")), ("sm", SMOTE(random_state=SEED)),
         ("clf", CatBoostClassifier(verbose=0, random_seed=SEED, thread_count=-1))]),
         {"clf__iterations": [300], "clf__depth": [4, 6], "clf__learning_rate": [0.05]}),
 "LightGBM": (ImbPipeline([("imp", SimpleImputer(strategy="median")), ("sm", SMOTE(random_state=SEED)),
         ("clf", lgb.LGBMClassifier(random_state=SEED, n_jobs=4, verbose=-1))]),
         {"clf__n_estimators": [300], "clf__num_leaves": [15, 31], "clf__learning_rate": [0.05], "clf__max_depth": [-1, 6]}),
 "XGBoost": (ImbPipeline([("imp", SimpleImputer(strategy="median")), ("sm", SMOTE(random_state=SEED)),
         ("clf", xgb.XGBClassifier(random_state=SEED, n_jobs=4, eval_metric="auc", verbosity=0))]),
         {"clf__n_estimators": [300], "clf__max_depth": [3, 6], "clf__learning_rate": [0.05]}),
}

rows, proba_store = [], {}
for name, (pipe, grid) in MODELS.items():
    t0 = time.time()
    try:
        gs = GridSearchCV(pipe, grid, scoring="roc_auc", cv=cv, n_jobs=1, refit=True)
        gs.fit(X_tr, y_tr)
    except Exception as e:
        print("  ", name, "FAILED:", str(e)[:200]); continue
    p = gs.predict_proba(X_te)[:, 1]
    proba_store[name] = p
    pred = (p >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    rows.append({
      "model": name,
      "cv_auroc": round(float(gs.best_score_), 4),
      "test_auroc": round(float(roc_auc_score(y_te, p)), 4),
      "auprc": round(float(average_precision_score(y_te, p)), 4),
      "accuracy": round(float(accuracy_score(y_te, pred)), 4),
      "sensitivity": round(float(tp/(tp+fn)), 4),
      "specificity": round(float(tn/(tn+fp)), 4),
      "f1": round(float(f1_score(y_te, pred)), 4),
      "brier": round(float(brier_score_loss(y_te, p)), 4),
      "ece": round(ece(y_te.values, p), 4),
      "best_params": {k.replace("clf__",""): v for k, v in gs.best_params_.items()},
      "seconds": round(time.time()-t0, 1),
    })
    print(" ", name, rows[-1]["test_auroc"], rows[-1]["cv_auroc"], "%.1fs" % rows[-1]["seconds"])

res = pd.DataFrame(rows).sort_values("test_auroc", ascending=False)
res.to_csv(BASE + "/results/02_model_performance.csv", index=False, encoding="utf-8-sig")
pd.DataFrame({"y_true": y_te.values, **proba_store}).to_csv(BASE + "/results/02_test_proba.csv", index=False)
json.dump({"n": int(len(df)), "n_stroke": int(df.cva.sum()), "n_train": int(len(X_tr)),
           "n_test": int(len(X_te)), "seed": SEED, "features": FEATS},
          open(BASE + "/results/02_split_manifest.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print()
print(res[["model","cv_auroc","test_auroc","auprc","accuracy","sensitivity","specificity","f1","ece"]].to_string(index=False))