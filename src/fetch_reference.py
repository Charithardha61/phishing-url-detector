"""Download the Tranco top-10,000 popular domains -> data/reference/top_domains.txt (used as a reputation allow-list)."""
import io, os, zipfile
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(ROOT, "data", "reference"), exist_ok=True)
r = requests.get("https://tranco-list.eu/top-1m.csv.zip", headers={"User-Agent": "student-research"}, timeout=120)
r.raise_for_status()
top = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read("top-1m.csv")),
                  header=None, names=["rank", "domain"]).head(10000)
out = os.path.join(ROOT, "data", "reference", "top_domains.txt")
open(out, "w").write("\n".join(top.domain.str.lower()) + "\n")
print(f"saved {len(top)} domains -> {out}")
