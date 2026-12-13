"""Train LR / RF / XGBoost on 4 configurations, evaluate clean AND under evasion attacks, pick the most robust,
calibrate if it helps, save models/model.joblib + reports.
  baseline-18      18 features
  extended-36      36 features
  extended-36+aug  36 features + adversarial augmentation of the training set
  stacked-37+aug   36 features + character n-gram score (stacked) + augmentation"""
import datetime, json, os, random, time
import joblib, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from urllib.parse import urlparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, brier_score_loss, confusion_matrix, ConfusionMatrixDisplay,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from augment import augment_url
from features import FEATURE_NAMES, FEATURE_NAMES_V2
from model_io import base_frame, text_of

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 42
THRESHOLDS = {"low": 0.30, "high": 0.70}
CONFIGS = [("baseline-18", FEATURE_NAMES, False, False), ("extended-36", FEATURE_NAMES_V2, False, False),
           ("extended-36+aug", FEATURE_NAMES_V2, True, False),
           ("stacked-37+aug", FEATURE_NAMES_V2 + ["ngram_score"], True, True)]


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


def make_ngram():
    return dict(vec=TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=15, max_features=20000,
                                    sublinear_tf=True, dtype=np.float32),
                lr=LogisticRegression(max_iter=500, C=3, solver="liblinear"))


if __name__ == "__main__":
    t_start = time.time()
    df = pd.read_csv(os.path.join(ROOT, "data/processed/dataset.csv"))
    urls, y = df.url.tolist(), df.label.values
    groups = df.url.map(registered_domain).values
    tr, te = next(GroupShuffleSplit(1, test_size=0.2, random_state=SEED).split(urls, y, groups))
    fit_i, cal_i = next(GroupShuffleSplit(1, test_size=0.15, random_state=SEED).split(tr, y[tr], groups[tr]))
    fit_idx, cal_idx = tr[fit_i], tr[cal_i]
    df.iloc[te].to_csv(os.path.join(ROOT, "data/processed/test_urls.csv"), index=False)

    rng = random.Random(SEED)       # adversarial copies of half the training rows (both classes, label unchanged)
    aug_idx = [i for i in fit_idx if rng.random() < 0.5]
    aug_urls = [augment_url(urls[i], rng) for i in aug_idx]
    att_urls = [augment_url(urls[i], random.Random(1000 + k)) for k, i in enumerate(te)]   # attacked test set
    print(f"fit {len(fit_idx)} (+{len(aug_idx)} adversarial copies) | calibrate {len(cal_idx)} | test {len(te)}")

    print("extracting features ...", flush=True)
    F = dict(fit=base_frame([urls[i] for i in fit_idx]), aug=base_frame(aug_urls), cal=base_frame([urls[i] for i in cal_idx]),
             te=base_frame([urls[i] for i in te]), att=base_frame(att_urls))
    y_fit, y_aug, y_cal, y_te = y[fit_idx], y[aug_idx], y[cal_idx], y[te]
    g_all = np.r_[groups[fit_idx], groups[aug_idx]]

    print("training character n-gram model (out-of-fold) ...", flush=True)
    txt_all = [text_of(urls[i]) for i in fit_idx] + [text_of(u) for u in aug_urls]
    y_all = np.r_[y_fit, y_aug]
    ng = make_ngram()
    Xt = ng["vec"].fit_transform(txt_all)
    oof = np.zeros(len(y_all))
    for a, b in GroupKFold(5).split(Xt, y_all, g_all):
        oof[b] = make_ngram()["lr"].fit(Xt[a], y_all[a]).predict_proba(Xt[b])[:, 1]
    ng["lr"].fit(Xt, y_all)
    sc = lambda us: ng["lr"].predict_proba(ng["vec"].transform([text_of(u) for u in us]))[:, 1]
    ng_score = dict(fit=oof[:len(fit_idx)], aug=oof[len(fit_idx):], cal=sc([urls[i] for i in cal_idx]),
                    te=sc([urls[i] for i in te]), att=sc(att_urls))

    def mat(part, cols, stacked):
        m = F[part].copy()
        if stacked:
            m["ngram_score"] = ng_score[part]
        return m[cols]

    rows, fitted = [], {}
    for fs, cols, aug, stacked in CONFIGS:
        Xtr = pd.concat([mat("fit", cols, stacked), mat("aug", cols, stacked)]) if aug else mat("fit", cols, stacked)
        ytr = np.r_[y_fit, y_aug] if aug else y_fit
        for name, m in get_models().items():
            t0 = time.perf_counter(); m.fit(Xtr, ytr); fit_s = time.perf_counter() - t0
            p = m.predict_proba(mat("te", cols, stacked))[:, 1]
            pa = m.predict_proba(mat("att", cols, stacked))[:, 1]
            f1c, f1a = f1_score(y_te, p >= .5), f1_score(y_te, pa >= .5)
            rows.append(dict(feature_set=fs, model_name=name, accuracy=accuracy_score(y_te, p >= .5),
                             precision=precision_score(y_te, p >= .5), recall=recall_score(y_te, p >= .5),
                             f1_score=f1c, roc_auc=roc_auc_score(y_te, p), f1_attacked=f1a,
                             robust_score=(f1c + f1a) / 2, brier=brier_score_loss(y_te, p), train_seconds=round(fit_s, 2)))
            fitted[(fs, name)] = (m, cols, stacked)
            print(f"{fs:<16} {name:<20} F1={f1c:.3f} AUC={rows[-1]['roc_auc']:.3f} | F1 under attack={f1a:.3f}", flush=True)

    res = pd.DataFrame(rows).round(4)
    res.to_csv(os.path.join(ROOT, "reports/model_comparison.csv"), index=False)
    ranked = res.sort_values(["robust_score", "roc_auc"], ascending=False)
    best = ranked.iloc[0]
    xg = ranked[ranked.model_name == "XGBoost"]
    if len(xg) and xg.iloc[0].robust_score >= best.robust_score - 0.01:   # XGBoost: exact fast native TreeSHAP + tiny file
        best = xg.iloc[0]
    fs, name = best.feature_set, best.model_name
    model, cols, stacked = fitted[(fs, name)]
    print(f"\nBEST (most robust): {name} on {fs}")

    p_cal = model.predict_proba(mat("cal", cols, stacked))[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip").fit(p_cal, y_cal)
    p_raw = model.predict_proba(mat("te", cols, stacked))[:, 1]
    p_iso = iso.predict(p_raw)
    calib = dict(brier_before=round(brier_score_loss(y_te, p_raw), 4), brier_after=round(brier_score_loss(y_te, p_iso), 4),
                 ece_before=round(ece(y_te, p_raw), 4), ece_after=round(ece(y_te, p_iso), 4))
    use_cal = calib["ece_after"] < calib["ece_before"]
    calib["applied"] = bool(use_cal)
    pd.DataFrame([calib]).to_csv(os.path.join(ROOT, "reports/calibration.csv"), index=False)
    print("calibration:", calib)

    fig, ax = plt.subplots(figsize=(5, 4.5))
    for pp, lab in ((p_raw, "raw"), (p_iso, "calibrated")):
        b = pd.cut(pp, np.linspace(0, 1, 11), include_lowest=True)
        g = pd.DataFrame({"p": pp, "y": y_te, "b": b}).groupby("b", observed=True).agg(p=("p", "mean"), y=("y", "mean"))
        ax.plot(g.p, g.y, marker="o", label=lab)
    ax.plot([0, 1], [0, 1], "k--", label="perfect"); ax.set_xlabel("predicted probability"); ax.set_ylabel("observed phishing rate")
    ax.set_title("Reliability curve"); ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "reports/calibration.png"), dpi=150); plt.close(fig)
    cm = confusion_matrix(y_te, ((p_iso if use_cal else p_raw) >= 0.5).astype(int))
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ConfusionMatrixDisplay(cm, display_labels=["Legit", "Phishing"]).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Confusion Matrix - {name} ({fs})"); fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "reports/confusion_matrix.png"), dpi=150); plt.close(fig)

    meta_p = os.path.join(ROOT, "data/processed/meta.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    bundle = dict(model=model, model_name=name, feature_set=fs, feature_columns=cols, thresholds=THRESHOLDS,
                  calibrator=iso if use_cal else None, calibration=calib, ngram=ng if stacked else None,
                  strip_scheme=meta.get("strip_scheme", False), matched=meta.get("match", False), metrics=best.to_dict(),
                  n_train=len(fit_idx), n_test=len(te), trained_at=datetime.datetime.now().isoformat(timespec="seconds"))
    joblib.dump(bundle, os.path.join(ROOT, "models/model.joblib"), compress=3)
    print(f"saved -> models/model.joblib | total {time.time() - t_start:.0f}s")
