"""Synthetic URL generator (fallback when real PhishTank/Tranco data is not available).
Deliberately includes OVERLAP (legit login pages, clean-looking https phishing)
so accuracy is realistic rather than ~100%. Replace with real data for the final report."""
import csv
import os
import random
import string

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
rnd = random.Random(42)
N = 6000

WORDS = ["apple", "garden", "river", "stone", "orbit", "maple", "cloud", "pixel", "forest", "harbor",
         "summit", "lotus", "falcon", "cobalt", "ember", "delta", "nimbus", "quartz", "willow", "zenith",
         "bright", "swift", "northern", "urban", "global", "metro", "prime", "union", "alpha", "beacon",
         "campus", "daily", "travel", "health", "learn", "music", "photo", "sports", "recipes", "careers"]
PATHW = ["products", "about", "contact", "news", "blog", "category", "item", "docs", "help", "store",
         "articles", "events", "team", "pricing", "download", "search", "reviews", "gallery", "faq", "terms"]
LOGINISH = ["login", "signin", "account/login", "my-account", "secure/checkout", "verify-email",
            "account/settings", "support/password-reset", "billing/invoices", "bank/branches"]
BRANDS = ["paypal", "amazon", "google", "microsoft", "apple", "netflix", "facebook", "instagram", "sbi",
          "hdfc", "icici", "paytm", "dhl", "fedex", "irs", "chase", "dropbox", "linkedin", "whatsapp"]
KEYS = ["login", "verify", "secure", "account", "update", "signin", "confirm", "bank", "password",
        "support", "billing", "wallet", "alert", "unlock"]
BAD_TLD = ["tk", "ml", "ga", "cf", "gq", "xyz", "top", "icu", "click", "work"]
FREE_HOSTS = ["weebly.com", "web.app", "github.io", "firebaseapp.com", "blogspot.com", "000webhostapp.com",
              "wixsite.com", "netlify.app"]
LEGIT_TLDS = ["com", "org", "net", "edu", "in", "co.uk", "io", "gov", "info", "app", "xyz", "top"]
LEGIT_W = [50, 10, 6, 5, 8, 4, 5, 2, 5, 3, 1.2, 0.8]


def rs(n, alpha=string.ascii_lowercase + string.digits):
    return "".join(rnd.choice(alpha) for _ in range(n))


def ip():
    return ".".join(str(rnd.randint(1, 254)) for _ in range(4))


def query(p=0.25, long=False):
    if rnd.random() > p:
        return ""
    k = rnd.randint(1, 3) if not long else rnd.randint(4, 8)
    keys = ["id", "ref", "utm_source", "page", "q", "lang", "session", "token", "cat", "sort"]
    return "?" + "&".join(f"{rnd.choice(keys)}={rs(rnd.randint(1, 6) if not long else rnd.randint(8, 24))}"
                          for _ in range(k))


def legit_path():
    roll = rnd.random()
    if roll < 0.25:
        return ""
    if roll < 0.35:
        return "/" + rnd.choice(LOGINISH)
    segs = []
    for _ in range(rnd.randint(1, 4)):
        s = rnd.choice(PATHW)
        if rnd.random() < 0.2:
            s += "-" + rnd.choice(PATHW)
        if rnd.random() < 0.15:
            s = str(rnd.randint(1, 99999))
        segs.append(s)
    path = "/" + "/".join(segs)
    if rnd.random() < 0.2:
        path += rnd.choice([".html", ".php", ".aspx"])
    return path


def legit_url():
    if rnd.random() < 0.01:
        return f"http://{ip()}/{rnd.choice(['admin', 'status', 'index.html'])}"
    name = rnd.choice(WORDS)
    if rnd.random() < 0.15:
        name += "-" + rnd.choice(WORDS)
    if rnd.random() < 0.05:
        name += str(rnd.randint(1, 99))
    tld = rnd.choices(LEGIT_TLDS, LEGIT_W)[0]
    sub = rnd.choice(["www", "www", "www", "blog", "docs", "shop", "mail", "support", "news", "m", "", "", ""])
    host = (sub + "." if sub else "") + f"{name}.{tld}"
    scheme = "https" if rnd.random() < 0.88 else "http"
    return f"{scheme}://{host}{legit_path()}{query()}"


def phish_url():
    style = rnd.choices(["brand_tld", "subdomain", "ip", "at", "free", "clean", "random"],
                        [25, 20, 8, 4, 15, 15, 13])[0]
    https = rnd.random() < 0.45
    scheme = "https" if https else "http"
    brand, key = rnd.choice(BRANDS), rnd.choice(KEYS)
    if style == "brand_tld":
        tld = rnd.choice(BAD_TLD) if rnd.random() < 0.6 else rnd.choice(["com", "net", "info", "online"])
        host = f"{brand}-{key}" + (f"-{rnd.choice(KEYS)}" if rnd.random() < .4 else "") + f".{tld}"
        path = "/" + "/".join(rnd.sample(KEYS, rnd.randint(1, 2))) if rnd.random() < 0.7 else ""
        return f"{scheme}://{host}{path}{query(.3)}"
    if style == "subdomain":
        host = f"{brand}.com.{key}-{rs(5)}.{rnd.choice(BAD_TLD + ['com', 'net'])}"
        if rnd.random() < .5:
            host = f"{key}.{host}"
        return f"{scheme}://{host}/{rnd.choice(KEYS)}{legit_path()}{query(.3)}"
    if style == "ip":
        return f"http://{ip()}/{brand}/{rnd.choice(KEYS)}.php{query(.4)}"
    if style == "at":
        return f"http://www.{brand}.com@{rs(8)}.{rnd.choice(BAD_TLD)}/{key}"
    if style == "free":
        host = f"{rs(rnd.randint(6, 12))}.{rnd.choice(FREE_HOSTS)}"
        path = ("/" + rnd.choice(KEYS)) if rnd.random() < 0.5 else ("/" + rs(6) if rnd.random() < .5 else "")
        return f"https://{host}{path}{query(.2)}"
    if style == "clean":
        host = f"{rnd.choice(WORDS)}{rnd.choice(WORDS)}{rnd.randint(1, 99)}.{rnd.choice(['com', 'net', 'org', 'info'])}"
        return f"{scheme}://{host}/{rnd.choice(['index.php', 'wp-content/', 'files/'])}{rs(rnd.randint(3, 8))}{query(.5)}"
    host = f"{rs(rnd.randint(10, 20))}.{rnd.choice(BAD_TLD + ['com', 'net'])}"
    return f"{scheme}://{host}/{rs(rnd.randint(16, 40))}{query(.8, long=True)}"


def build(fn, n):
    seen = set()
    while len(seen) < n:
        seen.add(fn())
    return sorted(seen)


def write(path, urls, extra=None):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url"] + (["date"] if extra else []))
        for u in urls:
            w.writerow([u] + ([extra] if extra else []))
    print(f"wrote {len(urls):>5} rows -> {os.path.relpath(path, ROOT)}")


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    write(os.path.join(RAW, "phishing.csv"), build(phish_url, N), extra="2026-12-01")
    write(os.path.join(RAW, "legit.csv"), build(legit_url, N))
