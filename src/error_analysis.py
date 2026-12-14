"""Evidence for the report: confidence intervals, ROC/PR curves, worst errors with SHAP reasons, error breakdown.
Run after train.py:  python src/error_analysis.py   -> reports/error_*.csv, roc_pr_curves.png, metrics_ci.csv"""
import os
import joblib, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, roc_auc_score, roc_curve
from explain import Explainer
from model_io import frame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: os.path.join(ROOT, "reports", f)

b = joblib.load(os.path.join(ROOT, "models/model.joblib"))
cols = b["feature_columns"]
te = pd.read_csv(os.path.join(ROOT, "data/processed/test_urls.csv"))
urls, y = te.url.tolist(), te.label.values
X = frame(urls, cols, b.get("ngram"))
p = b["model"].predict_proba(X)[:, 1]
if b.get("calibrator") is not None:
    p = b["calibrator"].predict(p)
pred = p >= 0.5
print(f"model: {b['model_name']} on {b['feature_set']} | test n = {len(y)}")

# 1) bootstrap 95% confidence intervals
rng = np.random.default_rng(0)
f1s, aucs = [], []
for _ in range(500):
    i = rng.integers(0, len(y), len(y))
    f1s.append(f1_score(y[i], pred[i])); aucs.append(roc_auc_score(y[i], p[i]))
ci = pd.DataFrame([dict(metric="F1", value=round(f1_score(y, pred), 4), ci_low=round(np.percentile(f1s, 2.5), 4), ci_high=round(np.percentile(f1s, 97.5), 4)),
                   dict(metric="ROC-AUC", value=round(roc_auc_score(y, p), 4), ci_low=round(np.percentile(aucs, 2.5), 4), ci_high=round(np.percentile(aucs, 97.5), 4)),
                   dict(metric="PR-AUC", value=round(average_precision_score(y, p), 4), ci_low=None, ci_high=None)])
ci.to_csv(R("metrics_ci.csv"), index=False)
print("\n" + ci.to_string(index=False))

# 2) ROC + precision-recall curves
fig, ax = plt.subplots(1, 2, figsize=(10, 4.5))
fpr, tpr, _ = roc_curve(y, p); ax[0].plot(fpr, tpr, lw=2); ax[0].plot([0, 1], [0, 1], "k--")
ax[0].set(xlabel="False positive rate", ylabel="True positive rate", title=f"ROC curve (AUC {roc_auc_score(y, p):.3f})")
pr, rc, _ = precision_recall_curve(y, p); ax[1].plot(rc, pr, lw=2)
ax[1].set(xlabel="Recall", ylabel="Precision", title=f"Precision-recall (AP {average_precision_score(y, p):.3f})")
fig.tight_layout(); fig.savefig(R("roc_pr_curves.png"), dpi=150); plt.close(fig)

# 3) most confident mistakes, with the SHAP reasons behind them
ex = Explainer(b["model"], b["model_name"], cols)
def top_reasons(i, k=3):
    c = ex.contributions(X.iloc[[i]])[0]
    o = np.argsort(-np.abs(c))[:k]
    return "; ".join(f"{cols[j]}={X.iloc[i, j]:g} ({'+' if c[j] > 0 else ''}{c[j]:.2f})" for j in o)
fp = np.where((y == 0) & pred)[0]; fn = np.where((y == 1) & ~pred)[0]
fp = fp[np.argsort(-p[fp])][:15]; fn = fn[np.argsort(p[fn])][:15]
for name, idx in (("false_positives", fp), ("false_negatives", fn)):
    pd.DataFrame([dict(url=urls[i], probability=round(float(p[i]), 3), top_reasons=top_reasons(i)) for i in idx]).to_csv(R(f"errors_{name}.csv"), index=False)
print(f"\nerrors at 0.5: {int(((y == 0) & pred).sum())} false positives, {int(((y == 1) & ~pred).sum())} false negatives")
print("most confident false positives (legit flagged):", *[f"  {p[i]:.2f} {urls[i][:90]}" for i in fp[:5]], sep="\n")
print("most confident misses (phishing passed):", *[f"  {p[i]:.2f} {urls[i][:90]}" for i in fn[:5]], sep="\n")

# 4) where does the model struggle?
d = X.copy(); d["y"], d["pred"] = y, pred
d["path"] = np.where(d.path_length > 1, "has path", "homepage only")
d["tld"] = np.where(d.has_suspicious_tld == 1, "abused TLD", "normal TLD")
d["length"] = pd.qcut(d.url_length, 3, labels=["short URL", "medium URL", "long URL"])
rows = []
for col in ("path", "tld", "length"):
    for g, s in d.groupby(col, observed=True):
        ph, lg = s[s.y == 1], s[s.y == 0]
        rows.append(dict(group=g, n=len(s), phishing_caught_pct=round(ph.pred.mean() * 100, 1) if len(ph) else None,
                         legit_flagged_pct=round(lg.pred.mean() * 100, 1) if len(lg) else None))
bd = pd.DataFrame(rows); bd.to_csv(R("error_breakdown.csv"), index=False)
print("\n" + bd.to_string(index=False))
