"""Turn a labelled URL dataset (Kaggle/UCI) into per-dataset files for fetch_real_data.py.

Step 1 - inspect:  python src/import_kaggle.py data/raw/FILE.csv
Step 2 - convert:  python src/import_kaggle.py data/raw/FILE.csv --tag NAME --url-col URL --label-col label --legit 1 --phish 0 [--phish-only | --legit-only]
Writes data/raw/NAME_legit.csv and/or data/raw/NAME_phish.csv. Check the printed samples!"""
import argparse, os, re
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("csv")
ap.add_argument("--tag")
ap.add_argument("--url-col")
ap.add_argument("--label-col")
ap.add_argument("--legit")
ap.add_argument("--phish")
ap.add_argument("--phish-only", action="store_true")
ap.add_argument("--legit-only", action="store_true")
a = ap.parse_args()

df = pd.read_csv(a.csv, low_memory=False)
print(f"Rows: {len(df)}\nColumns: {list(df.columns)}\n")
if not (a.url_col and a.label_col and a.legit is not None and a.phish is not None and a.tag):
    print("Columns with few distinct values (label candidates):")
    for c in df.columns:
        if df[c].nunique() <= 10:
            print(f"  {c}: {df[c].value_counts().to_dict()}")
    print("\nURL-like columns:", [c for c in df.columns if "url" in c.lower()])
    raise SystemExit("\nNow re-run with --tag NAME --url-col X --label-col Y --legit V --phish W")

tag = re.sub(r"[^a-z0-9]+", "", a.tag.lower())
urls = df[a.url_col].astype(str).str.strip()
labels = df[a.label_col].astype(str).str.strip().str.lower()
legit = pd.DataFrame({"url": urls[labels == a.legit.lower()]}).drop_duplicates()
phish = pd.DataFrame({"url": urls[labels == a.phish.lower()]}).drop_duplicates()


def show(name, d):
    s = d.url
    print(f"\n{name}: {len(d)} URLs | with http(s) scheme: {s.str.match(r'^https?://').mean():.0%} | "
          f"with path: {s.map(lambda u: '/' in re.sub(r'^https?://', '', u).rstrip('/')).mean():.0%} | avg length {s.str.len().mean():.0f}")
    print("  samples:", *s.sample(min(5, len(s)), random_state=1).tolist(), sep="\n    ")


if not a.phish_only:
    legit.to_csv(f"data/raw/{tag}_legit.csv", index=False); show("LEGIT", legit)
if not a.legit_only:
    phish.to_csv(f"data/raw/{tag}_phish.csv", index=False); show("PHISHING", phish)
print("\nIf the legit samples look like phishing, swap --legit and --phish.")
print("If most URLs have no scheme, use:  python src/prepare_data.py --strip-scheme")
