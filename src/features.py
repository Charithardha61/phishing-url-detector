"""features.py - URL string -> 18 deterministic numeric features (no network calls)."""
import ipaddress
import re
from urllib.parse import urlparse

FEATURE_NAMES = [
    "url_length", "domain_length", "path_length", "query_length",
    "dot_count", "hyphen_count", "underscore_count", "slash_count", "at_symbol_count",
    "question_count", "equals_count", "digit_count",
    "digit_ratio", "subdomain_count",
    "has_ip_address", "has_https",
    "has_suspicious_tld", "suspicious_word_count",
]

FEATURE_DESCRIPTIONS = {
    "url_length": "Total characters in the URL",
    "domain_length": "Length of the hostname",
    "path_length": "Length of the path component",
    "query_length": "Length of the query string",
    "dot_count": "Number of '.' characters",
    "hyphen_count": "Number of '-' characters (brand-spoofing)",
    "underscore_count": "Number of '_' characters",
    "slash_count": "Number of '/' characters (path depth)",
    "at_symbol_count": "Number of '@' characters (redirect trick)",
    "question_count": "Number of '?' characters",
    "equals_count": "Number of '=' characters (parameters)",
    "digit_count": "Number of digits in the URL",
    "digit_ratio": "Digits divided by URL length",
    "subdomain_count": "Subdomain nesting depth (www ignored)",
    "has_ip_address": "1 if host is a raw IP address",
    "has_https": "1 if scheme is https",
    "has_suspicious_tld": "1 if TLD is commonly abused (.tk, .ml, .xyz ...)",
    "suspicious_word_count": "Count of lure words (login, verify, secure ...)",
}

SUSPICIOUS_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "icu", "click",
                   "work", "support", "country", "loan", "zip", "mov", "rest", "buzz"}
SUSPICIOUS_WORDS = ("login", "signin", "verify", "secure", "account", "update", "bank",
                    "confirm", "password", "billing", "wallet", "unlock", "alert",
                    "suspend", "paypal", "webscr", "credential")
_SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu"}
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def normalize_url(url: str) -> str:
    """Validate + normalise. Raises ValueError with a user-friendly message."""
    url = (url or "").strip()
    if not url:
        raise ValueError("URL is empty")
    if len(url) > 2048:
        raise ValueError("URL is too long (max 2048 characters)")
    if re.search(r"\s", url):
        raise ValueError("URL must not contain whitespace")
    if not _SCHEME_RE.match(url):
        url = "http://" + url
    parsed = urlparse(url)  # may raise ValueError on malformed IPv6
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http/https URLs are supported")
    host = parsed.hostname
    if not host:
        raise ValueError("URL has no host name")
    if not (_is_ip(host) or "." in host):
        raise ValueError("Host name looks invalid")
    return url


def canonicalize_url(url: str) -> str:
    """Remove dataset-formatting artefacts: scheme -> http://, leading www., lone trailing slash."""
    rest = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://", "", url.strip())
    rest = re.sub(r"^www\d?\.", "", rest, flags=re.I)
    if re.fullmatch(r"[^/?#]+/", rest):
        rest = rest[:-1]
    return "http://" + rest


def extract_features(url: str) -> dict:
    p = urlparse(url)
    host = (p.hostname or "").lower()
    low = url.lower()
    n = max(len(url), 1)
    digits = sum(c.isdigit() for c in url)

    is_ip = _is_ip(host)
    labels = [l for l in host.split(".") if l]
    if is_ip or len(labels) < 2:
        subs, tld = 0, ""
    else:
        subs = len(labels) - 2
        if len(labels[-1]) == 2 and labels[-2] in _SECOND_LEVEL:
            subs -= 1                      # e.g. example.co.uk
        if labels[0] == "www":
            subs -= 1
        subs = max(subs, 0)
        tld = labels[-1]

    return {
        "url_length": len(url),
        "domain_length": len(host),
        "path_length": len(p.path),
        "query_length": len(p.query),
        "dot_count": url.count("."),
        "hyphen_count": url.count("-"),
        "underscore_count": url.count("_"),
        "slash_count": url.count("/"),
        "at_symbol_count": url.count("@"),
        "question_count": url.count("?"),
        "equals_count": url.count("="),
        "digit_count": digits,
        "digit_ratio": round(digits / n, 4),
        "subdomain_count": subs,
        "has_ip_address": int(is_ip),
        "has_https": int(p.scheme == "https"),
        "has_suspicious_tld": int(tld in SUSPICIOUS_TLDS),
        "suspicious_word_count": sum(w in low for w in SUSPICIOUS_WORDS),
    }


def feature_vector(url: str) -> list:
    d = extract_features(url)
    return [float(d[k]) for k in FEATURE_NAMES]
