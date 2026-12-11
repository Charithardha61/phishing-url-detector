"""Robustness: apply evasion tricks to held-out phishing URLs and measure how many are still caught."""
import os, random, re
import joblib, pandas as pd
from features import feature_vector_all, normalize_url, canonicalize_url, SUSPICIOUS_WORDS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rnd = random.Random(7)


def to_https(u): return re.sub(r"^http://", "https://", u)
def strip_words(u):
    for w in SUSPICIOUS_WORDS: u = re.sub(w, "x", u, flags=re.I)
    return u
def swap_tld(u): return re.sub(r"\.(tk|ml|ga|cf|gq|xyz|top|icu|click|work)(?=[/:?]|$)", ".com", u)
def pad_path(u): return u.rstrip("/") + "/" + "/".join(rnd.choice(["products", "about", "news", "blog"]) for _ in range(3))
def benign_query(u): return u + ("&" if "?" in u else "?") + "utm_source=newsletter&lang=en"

ATTACKS = {"baseline (no attack)": lambda u: u, "force HTTPS": to_https, "strip lure words": strip_words,
           "swap abused TLD -> .com": swap_tld, "pad benign path": pad_path, "append benign query": benign_query,
           "combined (all five)": lambda u: benign_query(pad_path(swap_tld(strip_words(to_https(u)))))}

if __name__ == "__main__":
    b = joblib.load(os.path.join(ROOT, "models/model.joblib"))
    cols, m = b["feature_columns"], b["model"]
    ph = pd.read_csv(os.path.join(ROOT, "data/processed/test_urls.csv")).query("label == 1").url.tolist()
    rows = []
    for name, fn in ATTACKS.items():
        urls = []
        for u in ph:
            try: urls.append(normalize_url(fn(u)))
            except ValueError: pass
        if b.get("strip_scheme"):
            urls = [canonicalize_url(u) for u in urls]
        p = m.predict_proba(pd.DataFrame([feature_vector_all(u, cols) for u in urls], columns=cols))[:, 1]
        if b.get("calibrator") is not None:
            p = b["calibrator"].predict(p)
        rows.append(dict(attack=name, n=len(urls), detected_pct=round((p >= .5).mean() * 100, 2),
                         flagged_suspicious_or_phishing_pct=round((p >= b["thresholds"]["low"]).mean() * 100, 2)))
    out = pd.DataFrame(rows); out.to_csv(os.path.join(ROOT, "reports/adversarial_results.csv"), index=False)
    print(out.to_string(index=False))
