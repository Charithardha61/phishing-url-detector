"""
prepare_data.py
---------------
Merges raw phishing + legitimate URL lists into one clean labelled dataset.

Input:
    data/raw/phishing.csv   (columns: url, date)
    data/raw/legit.csv      (column:  url)

Output:
    data/processed/dataset.csv   (columns: url, label, pos)

        label : 1 = phishing,  0 = legitimate
        pos   : relative position 0..1 inside each class
                (used for the time-based train/test split in train.py)

Run:
    python src/prepare_data.py
"""

import os
import sys

import pandas as pd

# ── paths ──────────────────────────────────────────────────────────────────

RAW_PHISH  = "data/raw/phishing.csv"
RAW_LEGIT  = "data/raw/legit.csv"
OUT_PATH   = "data/processed/dataset.csv"

if not os.path.exists(RAW_PHISH) or not os.path.exists(RAW_LEGIT):
    print("Raw data not found — generating sample data first ...")
    import subprocess
    subprocess.run([sys.executable, "src/generate_sample_data.py"], check=True)

# ── load ───────────────────────────────────────────────────────────────────

phish = pd.read_csv(RAW_PHISH)
legit = pd.read_csv(RAW_LEGIT)

# ── clean ──────────────────────────────────────────────────────────────────

phish["url"] = phish["url"].astype(str).str.strip()
legit["url"] = legit["url"].astype(str).str.strip()

if "date" not in phish.columns:
    phish["date"] = "2024-01-01"

phish["date"] = pd.to_datetime(phish["date"], errors="coerce")
phish["date"] = phish["date"].fillna(pd.Timestamp("2024-01-01"))

# Sort phishing oldest -> newest; shuffle legitimate (no timestamps available)
phish = phish.drop_duplicates("url").sort_values("date").reset_index(drop=True)
legit = legit.drop_duplicates("url").sample(frac=1, random_state=42).reset_index(drop=True)

phish["label"] = 1
legit["label"] = 0

# pos = relative position (0..1) inside each class
# train.py uses pos <= 0.70 for training, > 0.70 for testing
phish["pos"] = (phish.index + 1) / len(phish)
legit["pos"] = (legit.index + 1) / len(legit)

# ── merge ──────────────────────────────────────────────────────────────────

df = pd.concat([
    phish[["url", "label", "pos"]],
    legit[["url", "label", "pos"]],
]).drop_duplicates("url").reset_index(drop=True)

os.makedirs("data/processed", exist_ok=True)
df.to_csv(OUT_PATH, index=False)

print("Class distribution:")
print(df["label"].value_counts().rename({1: "phishing (1)", 0: "legitimate (0)"}).to_string())
print(f"\nTotal  : {len(df):,} URLs  ->  {OUT_PATH}")
print(f"Train  : {(df.pos <= 0.70).sum():,} URLs  (pos <= 0.70)")
print(f"Test   : {(df.pos > 0.70).sum():,} URLs  (pos >  0.70)")
