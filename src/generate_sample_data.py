"""
generate_sample_data.py
-----------------------
Generates synthetic labelled URL data for development and testing.

IMPORTANT: Replace output files with real PhishTank + Tranco data
           before training your final project model.

Run:
    python src/generate_sample_data.py

Output:
    data/raw/phishing.csv   (columns: url, date)
    data/raw/legit.csv      (column:  url)
"""

import os
import random
import string
from datetime import datetime, timedelta

import pandas as pd

random.seed(42)

# ── helpers ────────────────────────────────────────────────────────────────

def rand_str(n: int = 8) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def rand_date(start_days_ago: int = 365, end_days_ago: int = 0) -> str:
    base  = datetime.now() - timedelta(days=end_days_ago)
    delta = timedelta(days=random.randint(end_days_ago, start_days_ago))
    return (base - delta).strftime("%Y-%m-%d")


SUSPICIOUS  = ["login", "verify", "secure", "account", "update", "bank",
               "upi", "kyc", "confirm", "wallet", "free", "bonus"]
LEGIT_TLDS  = ["com", "org", "net", "edu", "gov", "io", "co.in"]
PHISH_TLDS  = ["xyz", "tk", "ml", "ga", "cf", "gq", "click", "top", "info"]
BRANDS      = ["amazon", "google", "microsoft", "apple", "facebook",
               "twitter", "linkedin", "github", "stackoverflow", "wikipedia"]
LEGIT_PATHS = [
    "", "/about", "/contact", "/products", "/blog", "/news",
    "/services", "/faq", "/help", "/support", "/careers",
    "/terms", "/privacy", "/login", "/signup", "/dashboard",
    "/api/v1/users", "/search?q=test", "/category/tech",
]

# ── phishing URL generators ────────────────────────────────────────────────

def make_phishing_url() -> str:
    pattern = random.randint(0, 5)
    kw      = random.choice(SUSPICIOUS)

    if pattern == 0:           # raw IP with suspicious path
        ip = ".".join(str(random.randint(1, 254)) for _ in range(4))
        return f"http://{ip}/{kw}?id={rand_str(6)}"

    if pattern == 1:           # brand + keyword hyphenated domain
        brand = random.choice(BRANDS)
        tld   = random.choice(PHISH_TLDS)
        return f"http://{brand}-{kw}-{rand_str(4)}.{tld}/{kw}"

    if pattern == 2:           # deep subdomain mimicking a brand
        brand = random.choice(BRANDS)
        tld   = random.choice(PHISH_TLDS)
        sub   = f"secure.{brand}.{kw}.{rand_str(4)}"
        return f"http://{sub}.{tld}/update?token={rand_str(12)}"

    if pattern == 3:           # URL shortener hiding destination
        shorteners = ["bit.ly", "tinyurl.com", "goo.gl", "t.co", "is.gd"]
        return f"http://{random.choice(shorteners)}/{rand_str(6)}"

    if pattern == 4:           # @ trick to hide real host
        brand = random.choice(BRANDS)
        evil  = rand_str(10) + ".xyz"
        return f"http://{brand}.com@{evil}/login"

    # punycode look-alike
    tld = random.choice(PHISH_TLDS)
    return f"http://xn--{rand_str(6)}.{tld}/{kw}"


# ── legitimate URL generator ───────────────────────────────────────────────

def make_legit_url() -> str:
    brand  = random.choice(BRANDS)
    tld    = random.choice(LEGIT_TLDS)
    sub    = random.choice(["", "www.", "blog.", "api.", "docs.", "shop."])
    path   = random.choice(LEGIT_PATHS)
    scheme = random.choices(["https", "http"], weights=[9, 1])[0]
    return f"{scheme}://{sub}{brand}.{tld}{path}"


# ── generate ───────────────────────────────────────────────────────────────

N = 5000    # URLs per class  (increase for better real-data models)

phish_rows = [{"url": make_phishing_url(), "date": rand_date()} for _ in range(N)]
legit_rows = [{"url": make_legit_url()} for _ in range(N)]

phish_df = pd.DataFrame(phish_rows).drop_duplicates("url")
legit_df = pd.DataFrame(legit_rows).drop_duplicates("url")

os.makedirs("data/raw", exist_ok=True)
phish_df.to_csv("data/raw/phishing.csv", index=False)
legit_df.to_csv("data/raw/legit.csv",    index=False)

print(f"Generated {len(phish_df):,} phishing URLs  ->  data/raw/phishing.csv")
print(f"Generated {len(legit_df):,} legitimate URLs ->  data/raw/legit.csv")
print()
print("NOTE: Replace these files with real PhishTank + Tranco data")
print("      before training your final project model.")
