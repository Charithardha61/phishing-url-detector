"""Global SHAP summary (mean |contribution| per feature) -> reports/shap_summary.png"""
import os
import joblib, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from features import feature_vector_all
from explain import Explainer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    b = joblib.load(os.path.join(ROOT, "models/model.joblib"))
    cols = b["feature_columns"]
    df = pd.read_csv(os.path.join(ROOT, "data/processed/test_urls.csv")).sample(200, random_state=1)
    X = pd.DataFrame([feature_vector_all(u, cols) for u in df.url], columns=cols)
    ex = Explainer(b["model"], b["model_name"], cols)
    imp = pd.Series(np.abs(ex.contributions(X)).mean(0), index=cols).sort_values()
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.barh(imp.index, imp.values, color="#2563eb")
    ax.set_xlabel("mean |SHAP value|"); ax.set_title(f"Global feature importance - {b['model_name']} ({ex.mode})")
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "reports/shap_summary.png"), dpi=150)
    imp.sort_values(ascending=False).round(4).to_csv(os.path.join(ROOT, "reports/shap_global.csv"), header=["mean_abs_shap"])
    print(imp.sort_values(ascending=False).head(8).round(4).to_string())
