"""
adversarial_test.py
-------------------
Measures how much recall drops when phishing URLs are lightly modified.
This demonstrates the model's real-world robustness (or lack thereof).

Output:
    reports/adversarial_results.csv

Run:
    python src/adversarial_test.py
"""

import os
import sys

import joblib
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import extract_features

# ── load model and test split ──────────────────────────────────────────────

bundle = joblib.load("models/model.joblib")
model, cols = bundle["model"], bundle["columns"]

df         = pd.read_csv("data/processed/dataset.csv")
test_phish = df[(df["pos"] > 0.70) & (df["label"] == 1)]["url"].tolist()

print(f"Testing on {len(test_phish):,} unseen phishing URLs ...\n")


# ── attack mutations ───────────────────────────────────────────────────────

def add_subdomain(u: str) -> str:
    """Prepend secure.login. to bypass subdomain features."""
    return u.replace("://", "://secure.login.", 1)

def add_path_padding(u: str) -> str:
    """Append 40 harmless chars to inflate path_length."""
    return u + "/" + "a" * 40

def add_www(u: str) -> str:
    """Prepend www. subdomain."""
    return u.replace("://", "://www.", 1)

def remove_keywords(u: str) -> str:
    """Replace common suspicious words with neutral equivalents."""
    replacements = {
        "login": "page",  "verify": "check", "secure": "site",
        "account": "info", "bank": "portal", "upi": "pay",
        "kyc": "form",    "confirm": "submit",
    }
    result = u.lower()
    for bad, good in replacements.items():
        result = result.replace(bad, good)
    return result


attacks = {
    "original URL":              lambda u: u,
    "extra subdomains":          add_subdomain,
    "long path padding (40 ch)": add_path_padding,
    "fake www. prefix":          add_www,
    "suspicious words removed":  remove_keywords,
}

# ── evaluate each attack ───────────────────────────────────────────────────

rows = []
for name, fn in attacks.items():
    modified = [fn(u) for u in test_phish]
    X        = pd.DataFrame([extract_features(u) for u in modified])[cols]
    recall   = float((model.predict_proba(X)[:, 1] >= 0.5).mean())
    drop     = (1.0 - recall) * 100
    rows.append({"attack": name, "recall": recall, "evasion_rate_pct": round(drop, 1)})
    marker = "  <-- weakness" if drop > 5 else ""
    print(f"  {name:<35s}  recall = {recall:.3f}  ({recall*100:.1f}%)  evasion = {drop:.1f}%{marker}")

print()
print("=" * 65)
print("A drop in recall = the attack helped phishing evade detection.")
print("Document every drop > 5 pp in your Limitations section.")

# ── save ───────────────────────────────────────────────────────────────────

os.makedirs("reports", exist_ok=True)
pd.DataFrame(rows).to_csv("reports/adversarial_results.csv", index=False)
print("\nSaved: reports/adversarial_results.csv")
