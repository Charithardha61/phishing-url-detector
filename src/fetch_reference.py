"""Download the Tranco list and create two files from it:
  data/reference/top_domains.txt   ranks 1-10,000      -> reputation allow-list AND the held-out popular test set
  data/raw/tranco_legit.csv        ranks 10,001-40,000 -> extra LEGIT homepages for training (disjoint from the above)
Why: bare legit homepages were rare in the training data, so the model wrongly flagged them."""
import io, os, zipfile
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(ROOT, "data", "reference"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "data", "raw"), exist_ok=True)
r = requests.get("https://tranco-list.eu/top-1m.csv.zip", headers={"User-Agent": "student-research"}, timeout=180)
r.raise_for_status()
top = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read("top-1m.csv")),
                  header=None, names=["rank", "domain"]).head(40000)
out = os.path.join(ROOT, "data", "reference", "top_domains.txt")
open(out, "w").write("\n".join(top.domain.head(10000).str.lower()) + "\n")
mid = top.iloc[10000:]
pd.DataFrame({"url": "https://" + mid.domain.str.lower()}).to_csv(os.path.join(ROOT, "data", "raw", "tranco_legit.csv"), index=False)
print(f"saved {min(len(top), 10000)} popular domains -> {out}")
print(f"saved {len(mid)} extra legit homepages -> data/raw/tranco_legit.csv")
