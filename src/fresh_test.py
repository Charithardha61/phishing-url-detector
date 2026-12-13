"""Generalisation check on data the model has never seen (run on your PC, needs internet).
  * OpenPhish live feed          -> different source and fresh URLs (recall)
  * Phishing.Database, URLs NOT in the training data -> unseen URLs, same family (recall)
  * Popular-domain homepages from data/reference/top_domains.txt -> false-positive rate (raw model, no allow-list)
Output: reports/fresh_test.csv"""
import os, random
import joblib, pandas as pd, requests
from features import canonicalize_url, normalize_url
from model_io import frame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "student-research"}


def fetch(url):
    try:
        r = requests.get(url, headers=UA, timeout=90); r.raise_for_status()
        return [u.strip() for u in r.text.splitlines() if u.strip().startswith("http")]
    except Exception as e:
        print("  download failed:", type(e).__name__); return []


def clean(urls, strip):
    out = []
    for u in urls:
        try:
            n = normalize_url(u); out.append(canonicalize_url(n) if strip else n)
        except ValueError:
            pass
    return out


if __name__ == "__main__":
    b = joblib.load(os.path.join(ROOT, "models/model.joblib"))
    cols, m, th = b["feature_columns"], b["model"], b["thresholds"]
    strip = b.get("strip_scheme", False)
    seen = set(pd.read_csv(os.path.join(ROOT, "data/processed/dataset.csv")).url)
    rnd = random.Random(7)
    sets = {}
    op = clean(fetch("https://openphish.com/feed.txt"), strip)
    if op: sets["OpenPhish live feed (phishing)"] = (op, 1)
    pdb = [u for u in clean(fetch("https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database/master/phishing-links-ACTIVE.txt"), strip) if u not in seen]
    if pdb: sets["Phishing.Database, unseen URLs (phishing)"] = (rnd.sample(pdb, min(3000, len(pdb))), 1)
    tp = os.path.join(ROOT, "data/reference/top_domains.txt")
    if os.path.exists(tp):
        doms = open(tp).read().split()
        sets["Popular-domain homepages (legit)"] = (clean([f"https://{d}" for d in rnd.sample(doms, min(1000, len(doms)))], strip), 0)
    rows = []
    for name, (us, label) in sets.items():
        p = m.predict_proba(frame(us, cols, b.get("ngram")))[:, 1]
        if b.get("calibrator") is not None:
            p = b["calibrator"].predict(p)
        flagged = (p >= th["low"]).mean() * 100
        hit = (p >= 0.5).mean() * 100
        rows.append(dict(test=name, n=len(us), metric="recall" if label else "false_positive_rate",
                         at_0_5_pct=round(hit, 1), flagged_suspicious_or_phishing_pct=round(flagged, 1)))
        print(f"{name:<44} n={len(us):>5}  {'caught' if label else 'wrongly flagged'} at 0.5: {hit:5.1f}%   suspicious+phishing: {flagged:5.1f}%")
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, "reports/fresh_test.csv"), index=False)
