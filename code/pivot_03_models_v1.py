# -*- coding: utf-8 -*-
"""主分析（院内死亡）：六模型，SMOTE 只在训练集内，10 折 CV。"""
import duckdb, pandas as pd, numpy as np, time, warnings, json
warnings.filterwarnings("ignore")
from sklearn.model_selection import train_test_split, StratifiedKFold, GridSearchCV
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (roc_auc_score, average_precision_score, accuracy_score,
                             f1_score, confusion_matrix, brier_score_loss)
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
import lightgbm as lgb, xgboost as xgb
from catboost import CatBoostClassifier

BASE = r"."
F15 = ["age","weight","gcs","anion_gap","sodium","potassium","lactate","ph","rbc","hf","htn","hld","pna","abx","vp"]
SEED = 42

base = pd.read_parquet(BASE + "/data/analysis_mimic.parquet")
mo = pd.read_parquet(BASE + "/data/outcome_mortality.parquet")
df = base.merge(mo[["stay_id","hospital_expire_flag"]], on="stay_id", how="left")
X = df[F15].astype(float); y = df["hospital_expire_flag"].astype(int)
print("n=%d 死亡=%d (%.2f%%)" % (len(df), y.sum(), 100*y.mean()))

Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.3,stratify=y,random_state=SEED)
print("训练 %d(%.2f%%) 测试 %d(%.2f%%)" % (len(Xtr),100*ytr.mean(),len(Xte),100*yte.mean()))
cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEED)

def ece(yt, p, n=10):
    b = np.clip(np.digitize(p, np.linspace(0,1,n+1))-1, 0, n-1); e=0.0
    for i in range(n):
        m=b==i
        if m.sum(): e += m.mean()*abs(yt[m].mean()-p[m].mean())
    return float(e)

MODELS = {
 "KNN": (ImbPipeline([("imp",SimpleImputer(strategy="median")),("sc",StandardScaler()),("sm",SMOTE(random_state=SEED)),("clf",KNeighborsClassifier())]),
         {"clf__n_neighbors":[5,11,21]}),
 "RandomForest": (ImbPipeline([("imp",SimpleImputer(strategy="median")),("sm",SMOTE(random_state=SEED)),("clf",RandomForestClassifier(random_state=SEED,n_jobs=4))]),
         {"clf__n_estimators":[300],"clf__max_depth":[6,12,None]}),
 "DecisionTree": (ImbPipeline([("imp",SimpleImputer(strategy="median")),("sm",SMOTE(random_state=SEED)),("clf",DecisionTreeClassifier(random_state=SEED))]),
         {"clf__max_depth":[4,6,10],"clf__min_samples_leaf":[20,50]}),
 "CatBoost": (ImbPipeline([("imp",SimpleImputer(strategy="median")),("sm",SMOTE(random_state=SEED)),("clf",CatBoostClassifier(verbose=0,random_seed=SEED,thread_count=4))]),
         {"clf__iterations":[400],"clf__depth":[4,6],"clf__learning_rate":[0.05]}),
 "LightGBM": (ImbPipeline([("imp",SimpleImputer(strategy="median")),("sm",SMOTE(random_state=SEED)),("clf",lgb.LGBMClassifier(random_state=SEED,n_jobs=4,verbose=-1))]),
         {"clf__n_estimators":[400],"clf__num_leaves":[15,31],"clf__learning_rate":[0.05],"clf__max_depth":[-1,6]}),
 "XGBoost": (ImbPipeline([("imp",SimpleImputer(strategy="median")),("sm",SMOTE(random_state=SEED)),("clf",xgb.XGBClassifier(random_state=SEED,n_jobs=4,eval_metric="auc",verbosity=0))]),
         {"clf__n_estimators":[400],"clf__max_depth":[3,6],"clf__learning_rate":[0.05]}),
}

rows, probs = [], {}
for name,(pipe,grid) in MODELS.items():
    t0=time.time()
    gs = GridSearchCV(pipe, grid, scoring="roc_auc", cv=cv, n_jobs=1, refit=True)
    gs.fit(Xtr,ytr)
    p = gs.predict_proba(Xte)[:,1]; probs[name]=p
    pred=(p>=0.5).astype(int)
    tn,fp,fn,tp = confusion_matrix(yte,pred).ravel()
    rows.append({"model":name,"cv_auroc":round(gs.best_score_,4),"test_auroc":round(roc_auc_score(yte,p),4),
                 "auprc":round(average_precision_score(yte,p),4),"accuracy":round(accuracy_score(yte,pred),4),
                 "sensitivity":round(tp/(tp+fn),4),"specificity":round(tn/(tn+fp),4),
                 "f1":round(f1_score(yte,pred),4),"brier":round(brier_score_loss(yte,p),4),
                 "ece":round(ece(yte.values,p),4),"seconds":round(time.time()-t0,1)})
    print("  %-14s test %.4f  cv %.4f  %.0fs" % (name, rows[-1]["test_auroc"], rows[-1]["cv_auroc"], rows[-1]["seconds"]))

res = pd.DataFrame(rows).sort_values("test_auroc",ascending=False)
res.to_csv(BASE+"/results/07_mortality_models.csv", index=False, encoding="utf-8-sig")
pd.DataFrame({"y_true":yte.values, **probs}).to_csv(BASE+"/results/07_mortality_proba.csv", index=False)
json.dump({"n":int(len(df)),"deaths":int(y.sum()),"n_train":int(len(Xtr)),"n_test":int(len(Xte)),"seed":SEED},
          open(BASE+"/results/07_manifest.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print()
print(res[["model","cv_auroc","test_auroc","auprc","sensitivity","specificity","f1","ece","brier"]].to_string(index=False))
