"""Train LR / Random Forest / XGBoost, compare, save best bundle to models/model.joblib."""
import os, time, datetime
import joblib, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from urllib.parse import urlparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, confusion_matrix, ConfusionMatrixDisplay)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from features import FEATURE_NAMES, feature_vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 42
THRESHOLDS = {"low": 0.30, "high": 0.70}


def registered_domain(u):
    parts = (urlparse(u).hostname or "").split(".")
    return ".".join(parts[-2:])


def get_models():
    models = {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=SEED)),
        "Random Forest": RandomForestClassifier(n_estimators=150, max_depth=16, min_samples_leaf=5, n_jobs=-1, random_state=SEED),
    }
    try:
        from xgboost import XGBClassifier
        models["XGBoost"] = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                                          eval_metric="logloss", random_state=SEED, n_jobs=-1)
    except ImportError:
        print("xgboost not installed - skipping")
    return models


if __name__ == "__main__":
    df = pd.read_csv(os.path.join(ROOT, "data/processed/dataset.csv"))
    X = pd.DataFrame([feature_vector(u) for u in df.url], columns=FEATURE_NAMES)
    y = df.label.values
    groups = df.url.map(registered_domain).values       # same domain never in both train and test
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED).split(X, y, groups))
    Xtr, Xte, ytr, yte = X.iloc[tr], X.iloc[te], y[tr], y[te]
    df.iloc[te].to_csv(os.path.join(ROOT, "data/processed/test_urls.csv"), index=False)
    print(f"train {len(tr)} | test {len(te)} | features {X.shape[1]}")

    rows, fitted = [], {}
    for name, m in get_models().items():
        t0 = time.perf_counter(); m.fit(Xtr, ytr); fit_s = time.perf_counter() - t0
        t0 = time.perf_counter(); proba = m.predict_proba(Xte)[:, 1]; inf_ms = (time.perf_counter() - t0) / len(Xte) * 1000
        pred = (proba >= 0.5).astype(int)
        rows.append(dict(model_name=name, accuracy=accuracy_score(yte, pred),
                         precision=precision_score(yte, pred), recall=recall_score(yte, pred),
                         f1_score=f1_score(yte, pred), roc_auc=roc_auc_score(yte, proba),
                         train_seconds=round(fit_s, 2), inference_ms_per_url=round(inf_ms, 4)))
        fitted[name] = (m, pred)
        print(f"{name:<20} F1={rows[-1]['f1_score']:.4f}  AUC={rows[-1]['roc_auc']:.4f}  fit={fit_s:.1f}s")

    res = pd.DataFrame(rows).round(4)
    res.to_csv(os.path.join(ROOT, "reports/model_comparison.csv"), index=False)
    best = res.sort_values(["f1_score", "roc_auc"], ascending=False).iloc[0]
    name = best.model_name
    model, pred = fitted[name]
    print("\nBEST MODEL:", name)

    cm = confusion_matrix(yte, pred)
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ConfusionMatrixDisplay(cm, display_labels=["Legit", "Phishing"]).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Confusion Matrix - {name}")
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "reports/confusion_matrix.png"), dpi=150); plt.close(fig)

    import json
    meta_p = os.path.join(ROOT, "data/processed/meta.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    bundle = dict(strip_scheme=meta.get("strip_scheme", False), matched=meta.get("match", False), model=model, model_name=name, feature_columns=FEATURE_NAMES, thresholds=THRESHOLDS,
                  metrics=best.to_dict(), n_train=len(tr), n_test=len(te),
                  trained_at=datetime.datetime.now().isoformat(timespec="seconds"))
    joblib.dump(bundle, os.path.join(ROOT, "models/model.joblib"), compress=3)
    print("saved -> models/model.joblib")
