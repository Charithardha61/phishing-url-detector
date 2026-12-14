"""Threshold trade-off report and setter (no retraining needed).
  python src/thresholds.py                 -> table: phishing recall vs legit false-flag rate for each threshold
  python src/thresholds.py --set 0.45 0.75 -> store new Safe/Suspicious/Phishing cut-offs in models/model.joblib"""
import argparse, os
import joblib, numpy as np, pandas as pd
from features import canonicalize_url
from model_io import frame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "models", "model.joblib")


def probs(b, urls):
    p = b["model"].predict_proba(frame(urls, b["feature_columns"], b.get("ngram")))[:, 1]
    return b["calibrator"].predict(p) if b.get("calibrator") is not None else p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs=2, type=float, metavar=("LOW", "HIGH"))
    a = ap.parse_args()
    b = joblib.load(PATH)
    if a.set:
        low, high = a.set
        assert 0 < low < high < 1, "need 0 < LOW < HIGH < 1"
        b["thresholds"] = {"low": low, "high": high}
        joblib.dump(b, PATH, compress=3)
        raise SystemExit(f"saved thresholds: Safe < {low} <= Suspicious < {high} <= Phishing")
    te = pd.read_csv(os.path.join(ROOT, "data/processed/test_urls.csv"))
    p, y = probs(b, te.url.tolist()), te.label.values
    tp = os.path.join(ROOT, "data/reference/top_domains.txt")
    pop = probs(b, [canonicalize_url("https://" + d) for d in open(tp).read().split()[:1000]]) if os.path.exists(tp) else None
    rows = []
    for t in np.arange(0.30, 0.86, 0.05):
        r = dict(threshold=round(t, 2), phishing_caught_pct=round((p[y == 1] >= t).mean() * 100, 1),
                 legit_flagged_pct=round((p[y == 0] >= t).mean() * 100, 1))
        if pop is not None:
            r["popular_homepages_flagged_pct"] = round((pop >= t).mean() * 100, 1)
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(ROOT, "reports", "threshold_tradeoff.csv"), index=False)
    print(out.to_string(index=False))
    print("\ncurrent thresholds:", b["thresholds"])
    print("Pick LOW where legit_flagged_pct is acceptable (about 10-20%) and phishing_caught_pct is still high,")
    print("and HIGH where legit_flagged_pct is small (about 3-8%). Then run:  python src/thresholds.py --set LOW HIGH")
