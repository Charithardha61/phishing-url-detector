"""Merge data/raw/phishing.csv + legit.csv -> data/processed/dataset.csv
Usage: python src/prepare_data.py [--strip-scheme] [--match] [--max-per-class 20000]
  --match : drop rows so both classes have the SAME mix of (https, has_path, length-quartile).
            Use only if audit_data.py shows big gaps; it removes shortcut features (and some real signal)."""
import argparse, os, re
import pandas as pd
from urllib.parse import urlparse
from features import normalize_url, canonicalize_url

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path, label, strip=False):
    df = pd.read_csv(path, usecols=["url"]).dropna()
    df["url"] = df["url"].astype(str).str.strip()
    ok = []
    for u in df["url"]:
        try:
            u2 = normalize_url(u)
            if strip:   # canonical form: removes scheme / www. / trailing-slash dataset artefacts
                u2 = canonicalize_url(u2)
            ok.append(u2)
        except ValueError:
            ok.append(None)
    df["url"] = ok
    bad = int(df["url"].isna().sum())
    df = df.dropna().drop_duplicates("url")
    df["label"] = label
    print(f"{os.path.basename(path):<14} kept {len(df):>6}  dropped(invalid) {bad}")
    return df


def match_traits(df):
    df = df.copy()
    df["https"] = df.url.str.startswith("https")
    df["has_path"] = df.url.map(lambda u: len(urlparse(u).path) > 1)
    df["len_bin"] = pd.qcut(df.url.str.len(), 4, labels=False, duplicates="drop")
    parts = []
    for _, g in df.groupby(["https", "has_path", "len_bin"]):
        n = g.label.value_counts()
        if len(n) < 2:
            continue
        k = int(n.min())
        parts += [g[g.label == 0].sample(k, random_state=42), g[g.label == 1].sample(k, random_state=42)]
    out = pd.concat(parts)
    return out.drop(columns=["https", "has_path", "len_bin"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", action="store_true")
    ap.add_argument("--strip-scheme", action="store_true", help="canonicalise every URL: http://, no www., no lone trailing slash (removes dataset-formatting shortcuts)")
    ap.add_argument("--max-per-class", type=int, default=20000)
    a = ap.parse_args()

    ph = load(os.path.join(ROOT, "data/raw/phishing.csv"), 1, a.strip_scheme)
    lg = load(os.path.join(ROOT, "data/raw/legit.csv"), 0, a.strip_scheme)
    both = set(ph.url) & set(lg.url)
    ph, lg = ph[~ph.url.isin(both)], lg[~lg.url.isin(both)]
    pool = pd.concat([ph, lg])
    if a.match:
        before = len(pool)
        pool = match_traits(pool)
        print(f"--match: {before} -> {len(pool)} rows (classes now share the same https/path/length mix)")
    ph, lg = pool[pool.label == 1], pool[pool.label == 0]
    n = min(len(ph), len(lg), a.max_per_class)
    df = pd.concat([ph.sample(n, random_state=42), lg.sample(n, random_state=42)])
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    out = os.path.join(ROOT, "data/processed/dataset.csv")
    df.to_csv(out, index=False)
    c = df.label.value_counts().to_dict()
    print(f"conflicts removed: {len(both)} | final rows: {len(df)} (legit {c.get(0, 0)}, phishing {c.get(1, 0)}) | nulls: {int(df.isna().sum().sum())}")
    if len(df) < 4000:
        print("NOTE: fewer than 4,000 rows - results will be noisy. Add more data if you can.")
    import json
    json.dump({"strip_scheme": bool(a.strip_scheme), "match": bool(a.match)}, open(os.path.join(ROOT, "data/processed/meta.json"), "w"))
    print("saved ->", out)
