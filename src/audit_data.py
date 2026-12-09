import pandas as pd
from urllib.parse import urlparse

df = pd.read_csv("data/processed/dataset.csv")
df["https"] = df.url.str.startswith("https")
df["has_path"] = df.url.map(lambda u: len(urlparse(u).path) > 1)
df["length"] = df.url.str.len()
print(df.groupby("label")[["https", "has_path", "length"]].mean().round(2))
print("\nlabel 0 = legit, label 1 = phishing")