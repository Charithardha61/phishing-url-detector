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
    return "http://" + rest.lower()   # source datasets differ in letter case (artefact) -> lowercase everything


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


# ---------------------------------------------------------------------------
# Extended feature set (v2): 19 extra lexical features -> 37 total
# ---------------------------------------------------------------------------
import math
from collections import Counter

EXTRA_NAMES = [
    "host_entropy", "path_entropy", "url_entropy", "longest_token", "avg_token_len", "token_count",
    "host_vowel_ratio", "host_digit_count", "longest_digit_run", "path_depth", "host_label_count",
    "longest_host_label", "has_long_hex", "special_char_count", "host_hyphen_count", "tld_length",
    "ampersand_count", "has_file_ext",
]
FEATURE_NAMES_V2 = FEATURE_NAMES + EXTRA_NAMES
FEATURE_DESCRIPTIONS.update({
    "host_entropy": "Randomness (Shannon entropy) of the host name",
    "path_entropy": "Randomness of path + query",
    "url_entropy": "Randomness of the whole URL",
    "longest_token": "Longest word/token in the URL",
    "avg_token_len": "Average token length",
    "token_count": "Number of word tokens",
    "host_vowel_ratio": "Vowels / letters in host (low = machine-generated)",
    "host_digit_count": "Digits inside the host name",
    "longest_digit_run": "Longest run of consecutive digits",
    "path_depth": "Number of path levels",
    "host_label_count": "Dot-separated labels in host",
    "longest_host_label": "Longest host label",
    "has_long_hex": "1 if a 16+ character hex token exists",
    "special_char_count": "Unusual characters in the URL",
    "host_hyphen_count": "Hyphens inside the host",
    "tld_length": "Length of the top-level domain",
    "ampersand_count": "Number of '&' (query parameters)",
    "has_file_ext": "1 if path ends in .php/.html/.asp ...",
})


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    c, n = Counter(s), len(s)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def extract_extra(url: str) -> dict:
    p = urlparse(url)
    host, path, q = (p.hostname or "").lower(), p.path, p.query
    rest = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://", "", url)
    toks = [t for t in re.split(r"[^a-zA-Z0-9]+", rest) if t]
    labs = [l for l in host.split(".") if l]
    letters = [c for c in host if c.isalpha()]
    digit_runs = re.findall(r"\d+", url)
    return {
        "host_entropy": round(_entropy(host), 4), "path_entropy": round(_entropy(path + q), 4),
        "url_entropy": round(_entropy(rest), 4),
        "longest_token": max((len(t) for t in toks), default=0),
        "avg_token_len": round(sum(len(t) for t in toks) / len(toks), 4) if toks else 0.0,
        "token_count": len(toks),
        "host_vowel_ratio": round(sum(c in "aeiou" for c in letters) / max(len(letters), 1), 4),
        "host_digit_count": sum(c.isdigit() for c in host),
        "longest_digit_run": max((len(x) for x in digit_runs), default=0),
        "path_depth": path.count("/"), "host_label_count": len(labs),
        "longest_host_label": max((len(l) for l in labs), default=0),
        "has_long_hex": int(bool(re.search(r"[0-9a-f]{16,}", url.lower()))),
        "special_char_count": len(re.findall(r"[^\w\-./:?=&%]", url)),
        "host_hyphen_count": host.count("-"), "tld_length": len(labs[-1]) if labs else 0,
        "ampersand_count": q.count("&"),
        "has_file_ext": int(bool(re.search(r"\.(php|html?|asp|aspx|jsp)$", path.lower()))),
    }


def extract_features_all(url: str) -> dict:
    d = extract_features(url)
    d.update(extract_extra(url))
    return d


def feature_vector_all(url: str, cols=None) -> list:
    d = extract_features_all(url)
    return [float(d[k]) for k in (cols or FEATURE_NAMES_V2)]


FEATURE_DESCRIPTIONS["ngram_score"] = "Text-pattern score from a character 3-5-gram model (stacked feature)"
