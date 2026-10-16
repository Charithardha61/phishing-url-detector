"""
shap_report.py
--------------
Generates a global SHAP summary plot showing which features matter most.

Requires models/model.joblib and data/processed/dataset.csv to exist.

Output:
    reports/shap_summary.png

Run:
    python src/shap_report.py
"""

import os
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import shap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import extract_features

# ── load ───────────────────────────────────────────────────────────────────

bundle = joblib.load("models/model.joblib")
model  = bundle["model"]
cols   = bundle["columns"]

df = pd.read_csv("data/processed/dataset.csv")

# Sample 500 URLs for speed (use more for a final project report)
sample = df.sample(min(500, len(df)), random_state=1)
X = pd.DataFrame([extract_features(u) for u in sample["url"]])[cols]

# ── SHAP values ────────────────────────────────────────────────────────────

print("Computing SHAP values ...")
explainer = shap.TreeExplainer(model)
sv        = explainer(X)

# Handle 3-D output from multi-output or multi-class models
v = sv.values[:, :, 1] if sv.values.ndim == 3 else sv.values

# ── plot ───────────────────────────────────────────────────────────────────

shap.summary_plot(v, X, show=False, plot_size=(10, 6))
plt.title("SHAP Feature Importance  -  Phishing URL Detector")
plt.tight_layout()

os.makedirs("reports", exist_ok=True)
plt.savefig("reports/shap_summary.png", bbox_inches="tight", dpi=150)
plt.close()

print("Saved: reports/shap_summary.png")
