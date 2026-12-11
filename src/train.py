"""Train LR / Random Forest / XGBoost on the 18-feature baseline AND the 37-feature extended set,
pick the best, calibrate its probabilities, save models/model.joblib + reports."""
import datetime, json, os, time
import joblib, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from urllib.parse import urlparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, brier_score_loss, confusion_matrix, ConfusionMatrixDisplay,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from features import FEATURE_NAMES, FEATURE_NAMES_V2, feature_vector_all

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 42
THRESHOLDS = {"low": 0.30, "high": 0.70}
FEATURE_SETS = {"baseline-18": FEATURE_NAMES, "extended-36": FEATURE_NAMES_V2}


def registered_domain(u):
    return ".".join((urlparse(u).hostname or "").split(".")[-2:])


def ece(y, p, bins=10):
    edges, e = np.linspace(0, 1, bins + 1), 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi) if hi < 1 else (p >= lo) & (p <= hi)
        if m.any():
            e += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(e)


def get_models():
    models = {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, random_state=SEED)),
        "Random Forest": RandomForestClassifier(n_estimators=150, max_depth=16, min_samples_leaf=5, n_jobs=-1, random_state=SEED),
    }
    try:
        from xgboost import XGBClassifier
        models["XGBoost"] = XGBClassifier(n_estimators=400, max_depth=7, learning_rate=0.08,
                                          eval_metric="logloss", random_state=SEED, n_jobs=-1)
    except ImportError:
        print("xgboost not installed - skipping")
    return models


if __name__ == "__main__":
    df = pd.read_csv(os.path.join(ROOT, "data/processed/dataset.csv"))
    X = pd.DataFrame([feature_vector_all(u, FEATURE_NAMES_V2) for u in df.url], columns=FEATURE_NAMES_V2)
    y = df.label.values
    groups = df.url.map(registered_domain).values
    tr, te = next(GroupShuffleSplit(1, test_size=0.2, random_state=SEED).split(X, y, groups))
    fit_i, cal_i = next(GroupShuffleSplit(1, test_size=0.15, random_state=SEED).split(tr, y[tr], groups[tr]))
    fit_idx, cal_idx = tr[fit_i], tr[cal_i]
    df.iloc[te].to_csv(os.path.join(ROOT, "data/processed/test_urls.csv"), index=False)
    print(f"fit {len(fit_idx)} | calibrate {len(cal_idx)} | test {len(te)} | feature sets: 18 and 36")

    rows, fitted = [], {}
    for fs, cols in FEATURE_SETS.items():
        for name, m in get_models().items():
            t0 = time.perf_counter(); m.fit(X.iloc[fit_idx][cols], y[fit_idx]); fit_s = time.perf_counter() - t0
            t0 = time.perf_counter(); proba = m.predict_proba(X.iloc[te][cols])[:, 1]
            inf_ms = (time.perf_counter() - t0) / len(te) * 1000
            pred = (proba >= 0.5).astype(int)
            rows.append(dict(feature_set=fs, model_name=name, accuracy=accuracy_score(y[te], pred),
                             precision=precision_score(y[te], pred), recall=recall_score(y[te], pred),
                             f1_score=f1_score(y[te], pred), roc_auc=roc_auc_score(y[te], proba),
                             brier=brier_score_loss(y[te], proba), train_seconds=round(fit_s, 2),
                             inference_ms_per_url=round(inf_ms, 4)))
            fitted[(fs, name)] = m
            print(f"{fs:<12} {name:<20} F1={rows[-1]['f1_score']:.4f}  AUC={rows[-1]['roc_auc']:.4f}")

    res = pd.DataFrame(rows).round(4)
    res.to_csv(os.path.join(ROOT, "reports/model_comparison.csv"), index=False)
    best = res.sort_values(["f1_score", "roc_auc"], ascending=False).iloc[0]
    fs, name = best.feature_set, best.model_name
    cols, model = FEATURE_SETS[fs], fitted[(fs, name)]
    print(f"\nBEST: {name} on {fs}")

    # ---- probability calibration (isotonic, fitted on a held-out calibration split) ----
    p_cal = model.predict_proba(X.iloc[cal_idx][cols])[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip").fit(p_cal, y[cal_idx])
    p_raw = model.predict_proba(X.iloc[te][cols])[:, 1]
    p_iso = iso.predict(p_raw)
    calib = dict(brier_before=round(brier_score_loss(y[te], p_raw), 4), brier_after=round(brier_score_loss(y[te], p_iso), 4),
                 ece_before=round(ece(y[te], p_raw), 4), ece_after=round(ece(y[te], p_iso), 4))
    pd.DataFrame([calib]).to_csv(os.path.join(ROOT, "reports/calibration.csv"), index=False)
    print("calibration:", calib)

    fig, ax = plt.subplots(figsize=(5, 4.5))
    for p, lab in ((p_raw, "raw"), (p_iso, "calibrated")):
        b = pd.cut(p, np.linspace(0, 1, 11), include_lowest=True)
        g = pd.DataFrame({"p": p, "y": y[te], "b": b}).groupby("b", observed=True).agg(p=("p", "mean"), y=("y", "mean"))
        ax.plot(g.p, g.y, marker="o", label=lab)
    ax.plot([0, 1], [0, 1], "k--", label="perfect"); ax.set_xlabel("predicted probability"); ax.set_ylabel("observed phishing rate")
    ax.set_title("Reliability curve"); ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "reports/calibration.png"), dpi=150); plt.close(fig)

    use_cal = calib["ece_after"] < calib["ece_before"]          # keep calibration only if it actually helps
    calib["applied"] = bool(use_cal)
    print("calibration applied:", use_cal)
    p_final = p_iso if use_cal else p_raw
    cm = confusion_matrix(y[te], (p_final >= 0.5).astype(int))
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ConfusionMatrixDisplay(cm, display_labels=["Legit", "Phishing"]).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Confusion Matrix - {name} ({fs})"); fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "reports/confusion_matrix.png"), dpi=150); plt.close(fig)

    meta_p = os.path.join(ROOT, "data/processed/meta.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    bundle = dict(model=model, model_name=name, feature_set=fs, feature_columns=cols, thresholds=THRESHOLDS,
                  calibrator=iso if use_cal else None, calibration=calib, strip_scheme=meta.get("strip_scheme", False),
                  matched=meta.get("match", False), metrics=best.to_dict(), n_train=len(fit_idx), n_test=len(te),
                  trained_at=datetime.datetime.now().isoformat(timespec="seconds"))
    joblib.dump(bundle, os.path.join(ROOT, "models/model.joblib"), compress=3)
    print("saved -> models/model.joblib")
