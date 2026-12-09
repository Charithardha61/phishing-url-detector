"""Merge data/raw/phishing.csv + legit.csv -> data/processed/dataset.csv (clean, dedup, balanced)."""
import os
import pandas as pd
from features import normalize_url

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path, label):
    df = pd.read_csv(path, usecols=["url"]).dropna()
    df["url"] = df["url"].astype(str).str.strip()
    ok = []
    for u in df["url"]:
        try:
            ok.append(normalize_url(u))
        except ValueError:
            ok.append(None)
    df["url"] = ok
    bad = df["url"].isna().sum()
    df = df.dropna().drop_duplicates("url")
    df["label"] = label
    print(f"{os.path.basename(path):<14} kept {len(df):>6}  dropped(invalid) {bad}")
    return df


if __name__ == "__main__":
    ph = load(os.path.join(ROOT, "data/raw/phishing.csv"), 1)
    lg = load(os.path.join(ROOT, "data/raw/legit.csv"), 0)
    both = set(ph.url) & set(lg.url)           # label conflicts -> remove from both
    ph, lg = ph[~ph.url.isin(both)], lg[~lg.url.isin(both)]
    n = min(len(ph), len(lg))
    df = pd.concat([ph.sample(n, random_state=42), lg.sample(n, random_state=42)])
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    out = os.path.join(ROOT, "data/processed/dataset.csv")
    df.to_csv(out, index=False)
    print(f"conflicts removed: {len(both)} | balanced rows: {len(df)} (per class {n}) | nulls: {int(df.isna().sum().sum())}")
    print("saved ->", out)
