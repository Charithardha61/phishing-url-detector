"""Bias audit: do the two classes differ on trivial traits the model could exploit?"""
import pandas as pd
from urllib.parse import urlparse

df = pd.read_csv("data/processed/dataset.csv")
df["https"] = df.url.str.startswith("https").astype(float)
df["has_path"] = df.url.map(lambda u: len(urlparse(u).path) > 1).astype(float)
df["length"] = df.url.str.len()
df["www"] = df.url.str.contains(r"^http://www\.").astype(float)
df["root_slash"] = df.url.map(lambda u: urlparse(u).path == "/").astype(float)
df["has_query"] = df.url.str.contains(r"\?").astype(float)
df["domain"] = df.url.map(lambda u: ".".join((urlparse(u).hostname or "").split(".")[-2:]))
print("Rows per class:", df.label.value_counts().sort_index().to_dict(), "(0 = legit, 1 = phishing)")
print("Unique domains per class:", df.groupby("label").domain.nunique().to_dict())
print()
t = df.groupby("label")[["https", "has_path", "has_query", "www", "root_slash", "length"]].mean().round(2)
print(t)
gap_https = abs(t.https[0] - t.https[1]); gap_path = abs(t.has_path[0] - t.has_path[1])
ratio = max(t.length) / max(min(t.length), 1)
print(f"\nGaps -> https: {gap_https:.2f} | has_path: {gap_path:.2f} | length ratio: {ratio:.2f}")
print("VERDICT:", "OK - classes look reasonably comparable" if gap_https < .25 and gap_path < .25 and ratio < 1.6
      else "BIASED - consider: python src/prepare_data.py --match   (or a better legit dataset)")
