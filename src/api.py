"""FastAPI backend: /predict (+/check alias), /batch, /health, /features, web UI at /."""
import os, re, time
from contextlib import asynccontextmanager
from typing import List, Optional
import joblib, pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, field_validator
from features import FEATURE_NAMES, FEATURE_DESCRIPTIONS, normalize_url, extract_features, canonicalize_url
from explain import Explainer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(ROOT, "models", "model.joblib")
STATE = {}


@asynccontextmanager
async def lifespan(app):
    if os.path.exists(MODEL_PATH):
        b = joblib.load(MODEL_PATH)
        STATE.update(bundle=b, explainer=Explainer(b["model"], b["model_name"], b["feature_columns"]))
    yield


app = FastAPI(title="Explainable Phishing URL Detector", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class URLInput(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def _valid(cls, v):
        return normalize_url(v)           # ValueError -> HTTP 422


class BatchInput(BaseModel):
    urls: List[str]


class Reason(BaseModel):
    feature: str
    value: float
    impact: float
    direction: str


class PredictResponse(BaseModel):
    url: str
    category: str
    phishing_probability: float
    shap_explanation: List[Reason]
    summary: str
    latency_ms: float
    model: str


def _bundle():
    if "bundle" not in STATE:
        raise HTTPException(503, "Model not trained yet. Run: python src/train.py")
    return STATE["bundle"]


def classify(p, th):
    return "Phishing" if p >= th["high"] else "Suspicious" if p >= th["low"] else "Safe"


def _frame(url, cols):
    f = extract_features(url)
    return pd.DataFrame([[float(f[c]) for c in cols]], columns=cols)


def _summary(cat, reasons):
    pos = [r for r in reasons if r["direction"] == "phishing"][:3]
    if cat == "Safe":
        return "No strong phishing indicators found in the URL structure."
    names = ", ".join(f"{r['feature']}={r['value']:g}" for r in pos) or "combined weak signals"
    return f"Flagged mainly because of: {names}."


def analyse(url, explain=True):
    b = _bundle(); t0 = time.perf_counter()
    cols = b["feature_columns"]
    X = _frame(canonicalize_url(url) if b.get("strip_scheme") else url, cols)   # same canonical form as training
    p = float(b["model"].predict_proba(X)[0, 1]); cat = classify(p, b["thresholds"])
    reasons = STATE["explainer"].explain(X) if explain else []
    return dict(url=url, category=cat, phishing_probability=round(p, 4), shap_explanation=reasons,
                summary=_summary(cat, reasons), latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                model=b["model_name"])


@app.post("/predict", response_model=PredictResponse)
def predict(payload: URLInput):
    return analyse(payload.url)


@app.post("/check", response_model=PredictResponse, include_in_schema=False)
def check(payload: URLInput):
    return analyse(payload.url)


@app.post("/batch")
def batch(payload: BatchInput):
    if not 1 <= len(payload.urls) <= 100:
        raise HTTPException(422, "Send between 1 and 100 URLs")
    out = []
    for raw in payload.urls:
        try:
            r = analyse(normalize_url(raw), explain=False)
            out.append({"url": r["url"], "category": r["category"], "phishing_probability": r["phishing_probability"]})
        except ValueError as e:
            out.append({"url": raw, "error": str(e)})
    return {"count": len(out), "results": out}


@app.get("/health")
def health():
    b = STATE.get("bundle")
    if not b:
        return {"status": "model_missing"}
    return {"status": "ok", "model": b["model_name"], "metrics": b["metrics"], "thresholds": b["thresholds"],
            "n_features": len(b["feature_columns"]), "scheme_normalised": b.get("strip_scheme", False), "class_matched": b.get("matched", False), "explainer": STATE["explainer"].mode, "trained_at": b["trained_at"]}


@app.get("/features")
def features():
    return [{"name": n, "description": FEATURE_DESCRIPTIONS[n]} for n in FEATURE_NAMES]


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(ROOT, "web", "index.html"))
