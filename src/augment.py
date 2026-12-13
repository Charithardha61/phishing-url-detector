"""Evasion-style URL perturbations used for adversarial training and robust evaluation."""
import random
import re
from features import SUSPICIOUS_WORDS

SEGS = ["products", "about", "news", "blog", "help", "shop", "docs", "support", "gallery", "events", "category", "item"]
PARAMS = ["utm_source=newsletter", "lang=en", "ref=home", "page=2", "sort=asc", "view=full", "utm_medium=email", "cat=12"]
BAD_TLD = re.compile(r"\.(tk|ml|ga|cf|gq|xyz|top|icu|click|work)(?=[/:?]|$)")


def add_query(u, rng):
    extra = "&".join(rng.sample(PARAMS, rng.randint(1, 3)))
    if "?" in u:
        return u + "&" + extra
    return (u + "/?" if re.fullmatch(r"https?://[^/?]+", u) else u + "?") + extra


def pad_path(u, rng):
    base, sep, q = u.partition("?")
    return base.rstrip("/") + "/" + "/".join(rng.sample(SEGS, rng.randint(1, 3))) + sep + q


def swap_tld(u, rng):
    return BAD_TLD.sub(".com", u, count=1)


def strip_words(u, rng):
    for w in SUSPICIOUS_WORDS:
        u = re.sub(w, "x", u, flags=re.I)
    return u


OPS = [add_query, add_query, pad_path, swap_tld, strip_words]


def augment_url(u, rng):
    """Apply one random perturbation (falls back to add_query if nothing changed). Keeps URLs lower-case."""
    out = rng.choice(OPS)(u, rng)
    if out == u:
        out = add_query(u, rng)
    return out.lower()
