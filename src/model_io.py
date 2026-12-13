"""Shared feature building for training, API and reports (keeps train/serve parity, incl. the n-gram score)."""
import re
import numpy as np
import pandas as pd
from features import FEATURE_NAMES_V2, extract_features_all


def text_of(url):
    return re.sub(r"^https?://", "", url)


def ngram_scores(ngram, urls):
    return ngram["lr"].predict_proba(ngram["vec"].transform([text_of(u) for u in urls]))[:, 1]


def base_frame(urls):
    return pd.DataFrame([[float(extract_features_all(u)[c]) for c in FEATURE_NAMES_V2] for u in urls], columns=FEATURE_NAMES_V2)


def frame(urls, cols, ngram=None):
    df = base_frame(urls)
    if ngram is not None:
        df["ngram_score"] = ngram_scores(ngram, urls)
    return df[list(cols)]
