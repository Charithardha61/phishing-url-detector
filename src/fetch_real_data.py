"""Collect REAL data (run on your PC, needs internet).
PHISHING: OpenPhish feed + Phishing.Database (auto) + data/raw/phishtank.csv + every data/raw/*_phish.csv
LEGIT   : every data/raw/*_legit.csv + data/raw/legit_cc.csv   (no Tranco fallback: it is biased)
Each source is capped (--cap, default 20000) so no single source dominates."""
import argparse, glob, os, random
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
UA = {"User-Agent": "Mozilla/5.0 (student research project)"}
PHISHDB = "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database/master/phishing-links-ACTIVE.txt"


def read_urls(path):
    df = pd.read_csv(path, low_memory=False)
    col = next((c for c in df.columns if c.strip().lower() == "url"), None)
    if col is None:
        raise SystemExit(f"{path} has no 'url' column. Columns: {list(df.columns)}")
    return df[col].astype(str).str.strip().drop_duplicates().tolist()


def download_lines(url, label):
    try:
        r = requests.get(url, headers=UA, timeout=90)
        r.raise_for_status()
        lines = [u.strip() for u in r.text.splitlines() if u.strip().startswith("http")]
        print(f"  {label:<34} {len(lines):>7} URLs")
        return lines
    except Exception as e:
        print(f"  {label:<34} FAILED ({type(e).__name__})")
        return []


def capped(urls, cap, label):
    if len(urls) > cap:
        urls = random.Random(42).sample(urls, cap)
        print(f"    {label}: sampled to {cap}")
    return urls


def collect(files, cap, extra=()):
    urls = []
    for p in files:
        s = read_urls(p)
        print(f"  {os.path.basename(p):<34} {len(s):>7} URLs")
        urls += capped(s, cap, os.path.basename(p))
    return urls + list(extra)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=20000)
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    legacy = [p for p in ("legit_urls_with_paths.csv", "extra_phishing.csv") if os.path.exists(os.path.join(RAW, p))]
    if legacy:
        print("NOTE: ignoring old files", legacy, "(delete them; use *_legit.csv / *_phish.csv)\n")

    print("PHISHING sources:")
    ph = download_lines("https://openphish.com/feed.txt", "OpenPhish")
    ph += capped(download_lines(PHISHDB, "Phishing.Database"), a.cap, "Phishing.Database")
    files = sorted(glob.glob(os.path.join(RAW, "*_phish.csv")))
    pt = os.path.join(RAW, "phishtank.csv")
    ph = collect(files + ([pt] if os.path.exists(pt) else []), a.cap, ph)
    ph = pd.DataFrame({"url": ph}).drop_duplicates()
    ph["date"] = pd.Timestamp.today().date().isoformat()
    ph.to_csv(os.path.join(RAW, "phishing.csv"), index=False)
    print(f"=> phishing.csv: {len(ph)} unique URLs\n")

    print("LEGIT sources:")
    lfiles = sorted(glob.glob(os.path.join(RAW, "*_legit.csv")))
    cc = os.path.join(RAW, "legit_cc.csv")
    lg = collect(lfiles + ([cc] if os.path.exists(cc) else []), a.cap)
    if not lg:
        raise SystemExit("No legit data found. Import a dataset with --legit-only first (see docs).")
    lg = pd.DataFrame({"url": lg}).drop_duplicates()
    lg.to_csv(os.path.join(RAW, "legit.csv"), index=False)
    print(f"=> legit.csv: {len(lg)} URLs")
    print("\nNext: python src/prepare_data.py [--strip-scheme]   then   python src/audit_data.py")
