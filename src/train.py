"""
train.py
--------
Trains and compares three classifiers on the labelled URL dataset,
then saves the best tree-based model for use by the API.

Models compared:
    Logistic Regression  (simple interpretable baseline)
    Random Forest        (strong ensemble)
    XGBoost              (gradient-boosted trees)

Split strategy (time-based):
    oldest 70% of each class  ->  training
    newest 30%                ->  testing
    This mimics real use: the model must catch phishing it has never seen.

Outputs:
    reports/model_comparison.csv
    reports/confusion_matrix.png
    models/model.joblib

Run:
    python src/train.py
"""

import os
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

# Add src/ to path so features.py is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import extract_features

# ── load dataset ───────────────────────────────────────────────────────────

DATASET = "data/processed/dataset.csv"

if not os.path.exists(DATASET):
    print("Dataset not found — running prepare_data.py ...")
    import subprocess
    subprocess.run([sys.executable, "src/prepare_data.py"], check=True)

df = pd.read_csv(DATASET)
print(f"Loaded: {len(df):,} URLs")
print(df["label"].value_counts().to_string())

# ── feature extraction ─────────────────────────────────────────────────────

print("\nExtracting features ...")
X = pd.DataFrame([extract_features(u) for u in df["url"]])
y = df["label"]

# ── time-based split ───────────────────────────────────────────────────────

mask = df["pos"] <= 0.70
Xtr, Xte = X[mask], X[~mask]
ytr, yte  = y[mask], y[~mask]

print(f"\nTrain: {len(Xtr):,}  |  Test: {len(Xte):,}")

# ── define models ──────────────────────────────────────────────────────────

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, random_state=42),
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=300, random_state=42, n_jobs=-1,
    ),
    "XGBoost": XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1,
        eval_metric="logloss", random_state=42, verbosity=0,
    ),
}

# ── train & evaluate ───────────────────────────────────────────────────────

rows, fitted = [], {}

for name, model in models.items():
    print(f"\nTraining {name} ...")
    model.fit(Xtr, ytr)

    prob = model.predict_proba(Xte)[:, 1]
    pred = (prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(yte, pred).ravel()

    rows.append({
        "model":               name,
        "accuracy":            accuracy_score(yte, pred),
        "precision":           precision_score(yte, pred, zero_division=0),
        "recall":              recall_score(yte, pred, zero_division=0),
        "f1":                  f1_score(yte, pred, zero_division=0),
        "roc_auc":             roc_auc_score(yte, prob),
        "false_positive_rate": fp / (fp + tn) if (fp + tn) > 0 else 0,
    })
    fitted[name] = model

# ── print & save comparison table ─────────────────────────────────────────

results = pd.DataFrame(rows).round(4)
print("\n" + "=" * 72)
print("MODEL COMPARISON")
print("=" * 72)
print(results.to_string(index=False))

os.makedirs("reports", exist_ok=True)
results.to_csv("reports/model_comparison.csv", index=False)
print("\nSaved: reports/model_comparison.csv")

# ── pick best tree model (needed for SHAP explanations in the API) ─────────

tree_results = results[results["model"] != "Logistic Regression"]
best_name    = tree_results.sort_values("f1", ascending=False).iloc[0]["model"]
best_model   = fitted[best_name]
print(f"Best model (by F1): {best_name}")

# ── confusion matrix ───────────────────────────────────────────────────────

fig, ax = plt.subplots(figsize=(5, 4))
ConfusionMatrixDisplay.from_estimator(
    best_model, Xte, yte,
    display_labels=["Legitimate", "Phishing"],
    cmap="Blues", ax=ax,
)
ax.set_title(f"Confusion Matrix  -  {best_name}")
plt.tight_layout()
plt.savefig("reports/confusion_matrix.png", dpi=150, bbox_inches="tight")
plt.close()
print("Saved: reports/confusion_matrix.png")

# ── save model bundle ──────────────────────────────────────────────────────

os.makedirs("models", exist_ok=True)
bundle = {
    "model":   best_model,
    "columns": list(X.columns),
    "name":    best_name,
    "metrics": results[results["model"] == best_name].to_dict(orient="records")[0],
}
joblib.dump(bundle, "models/model.joblib")
print("Saved: models/model.joblib")
print("\nDone.  Start the API with:")
print("  uvicorn api:app --app-dir src --reload --port 8000")
