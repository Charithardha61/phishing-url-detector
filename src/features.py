"""
features.py
-----------
Converts any URL string into 18 numeric features.
No internet access required — uses the bundled tldextract suffix list.
"""

import math
import re
from urllib.parse import urlparse

import tldextract

# Offline mode: uses the suffix list bundled with tldextract installation.
_extract = tldextract.TLDExtract(suffix_list_urls=())

SUSPICIOUS_WORDS = (
    "login", "verify", "update", "secure", "account", "bank",
    "upi", "kyc", "free", "bonus", "confirm", "wallet",
    "signin", "password", "credential", "paypal", "ebay",
    "amazon", "apple", "microsoft", "support",
)

URL_SHORTENERS = (
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "is.gd",
    "ow.ly", "cutt.ly", "rb.gy", "short.io", "bl.ink",
)

_IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def _entropy(s: str) -> float:
    """Shannon entropy of a string."""
    if not s:
        return 0.0
    probs = [s.count(c) / len(s) for c in set(s)]
    return -sum(p * math.log2(p) for p in probs)


def extract_features(url: str) -> dict:
    """
    Convert a URL string into a dict of 18 numeric features.

    Parameters
    ----------
    url : str
        Raw URL with or without scheme.

    Returns
    -------
    dict
        feature_name -> numeric value
    """
    if "://" not in url:
        url = "http://" + url

    parsed = urlparse(url)
    host   = parsed.hostname or ""
    ext    = _extract(url)
    sub    = ext.subdomain
    lower  = url.lower()

    return {
        "url_length":       len(url),
        "host_length":      len(host),
        "path_length":      len(parsed.path),
        "num_dots":         host.count("."),
        "num_hyphens":      host.count("-"),
        "num_digits":       sum(c.isdigit() for c in url),
        "digit_ratio":      round(sum(c.isdigit() for c in url) / max(len(url), 1), 4),
        "num_subdomains":   len([s for s in sub.split(".") if s]),
        "has_at":           int("@" in url),
        "has_ip_host":      int(bool(_IP_RE.match(host))),
        "uses_https":       int(parsed.scheme == "https"),
        "num_params":       len([q for q in parsed.query.split("&") if q]),
        "suspicious_words": sum(w in lower for w in SUSPICIOUS_WORDS),
        "is_shortener":     int(host in URL_SHORTENERS),
        "host_entropy":     round(_entropy(host), 4),
        "has_port":         int(parsed.port is not None),
        "has_punycode":     int("xn--" in host),
        "tld_length":       len(ext.suffix),
    }


FEATURE_DESCRIPTIONS = {
    "url_length":       "Total URL length - phishing URLs are often long to hide the real domain",
    "host_length":      "Hostname length - very long hostnames are suspicious",
    "path_length":      "Path length - extra-long paths obscure the true destination",
    "num_dots":         "Dots in hostname - many subdomains mimic trusted names (login.bank.evil.com)",
    "num_hyphens":      "Hyphens in hostname - secure-bank-login style names are common fakes",
    "num_digits":       "Total digits in URL - randomly-generated domains have many digits",
    "digit_ratio":      "Fraction of URL that is digits - high ratio signals random generation",
    "num_subdomains":   "Subdomain depth - deeper nesting often hides a malicious domain",
    "has_at":           "Contains @ symbol - can hide the real destination host",
    "has_ip_host":      "Host is a raw IP address - legitimate sites rarely use bare IPs",
    "uses_https":       "Uses HTTPS - HTTPS alone does not mean safe, but the pattern carries signal",
    "num_params":       "Number of query parameters - many params can encode tracking or redirects",
    "suspicious_words": "Count of phishing keywords (login, verify, upi, kyc...) found in URL",
    "is_shortener":     "URL shortener domain - hides the true destination",
    "host_entropy":     "Shannon entropy of hostname - randomly-generated domains look noisy",
    "has_port":         "Explicit port in URL - unusual for legitimate sites",
    "has_punycode":     "Punycode (xn--) - look-alike international characters spoofing real brands",
    "tld_length":       "TLD length - unusual or long suffixes can be a weak phishing signal",
}


if __name__ == "__main__":
    import json
    urls = [
        "https://www.google.com",
        "https://accounts.google.com/signin",
        "http://secure-login.example.xyz/verify?id=1",
        "http://192.168.1.100/phishing",
        "http://paypal-account-verify.free-login.tk/secure/update",
        "https://bit.ly/3xample",
    ]
    for u in urls:
        print(f"\n{u}")
        print(json.dumps(extract_features(u), indent=2))
