"""Download REAL data (run on your own machine - needs internet).
 phishing: OpenPhish free feed (+ PhishTank CSV if you download it manually -> data/raw/phishtank.csv with a 'url' column)
 legit   : Tranco top-sites list (domains only) -> turned into URLs by sampling common paths from the same site
           ***Bias trap***: bare domains vs phishing URLs with paths makes the model learn 'has path = phishing'.
           So we ALSO accept your own crawl list at data/raw/legit_urls_with_paths.csv (column 'url'): strongly recommended.
Usage: python src/fetch_real_data.py"""
import os, io, zipfile, random
import pandas as pd, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
UA = {"User-Agent": "Mozilla/5.0 (student research project)"}
PATHS = ["", "/", "/about", "/contact", "/login", "/account", "/products", "/blog", "/news", "/help/faq",
         "/search?q=test", "/support/contact-us", "/careers", "/privacy", "/signin"]


def phishing():
    frames = []
    r = requests.get("https://openphish.com/feed.txt", headers=UA, timeout=60); r.raise_for_status()
    frames.append(pd.DataFrame({"url": [u.strip() for u in r.text.splitlines() if u.startswith("http")]}))
    pt = os.path.join(RAW, "phishtank.csv")
    if os.path.exists(pt):
        frames.append(pd.read_csv(pt)[["url"]])
    df = pd.concat(frames).drop_duplicates()
    df["date"] = pd.Timestamp.today().date().isoformat()
    df.to_csv(os.path.join(RAW, "phishing.csv"), index=False); print("phishing rows:", len(df))


def legit(n=15000):
    own = os.path.join(RAW, "legit_urls_with_paths.csv")
    if os.path.exists(own):
        df = pd.read_csv(own)[["url"]]
    else:
        z = requests.get("https://tranco-list.eu/top-1m.csv.zip", headers=UA, timeout=120); z.raise_for_status()
        top = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(z.content)).read("top-1m.csv")),
                          header=None, names=["rank", "domain"]).head(n)
        rnd = random.Random(42)
        df = pd.DataFrame({"url": ["https://" + d + rnd.choice(PATHS) for d in top.domain]})
    df.drop_duplicates().to_csv(os.path.join(RAW, "legit.csv"), index=False); print("legit rows:", len(df))


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True); phishing(); legit()
    print("Now run: python src/prepare_data.py && python src/train.py")
