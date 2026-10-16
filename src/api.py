"""
api.py
------
FastAPI backend for the Phishing URL Detection System.

AUTO-BOOT: if models/model.joblib does not exist, the API trains a model
automatically on startup using synthetic data so cold deployments work
immediately on Render / Railway / any PaaS.

Endpoints:
    GET  /           serve web/index.html  (standalone web demo)
    POST /check      classify a single URL
    POST /batch      classify up to 100 URLs at once
    GET  /health     model status and metrics
    GET  /features   list all 18 features with descriptions
    GET  /docs       auto-generated Swagger UI (disabled in production)

Run locally:
    uvicorn api:app --app-dir src --reload --port 8000
"""

import os
import sys
import subprocess

# ── ensure src/ is on the path when run via --app-dir src ─────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── paths ──────────────────────────────────────────────────────────────────
_HERE      = os.path.dirname(os.path.abspath(__file__))
_ROOT      = os.path.abspath(os.path.join(_HERE, ".."))
MODEL_PATH = os.path.join(_ROOT, "models", "model.joblib")
WEB_DIR    = os.path.join(_ROOT, "web")

# ── auto-train if model is missing (cold start on PaaS) ───────────────────
if not os.path.exists(MODEL_PATH):
    print("⚙️  Model not found — running auto-train on startup …")
    for script in ("src/generate_sample_data.py",
                   "src/prepare_data.py",
                   "src/train.py"):
        subprocess.run([sys.executable, script], check=True, cwd=_ROOT)
    print("✅  Auto-train complete.")

# ── imports (after auto-train so model exists) ────────────────────────────
from typing import List

import joblib
import pandas as pd
import shap
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from features import extract_features, FEATURE_DESCRIPTIONS

# ── load model ─────────────────────────────────────────────────────────────
bundle    = joblib.load(MODEL_PATH)
model     = bundle["model"]
cols      = bundle["columns"]
USE_SHAP  = bundle["name"] != "Logistic Regression"
explainer = shap.TreeExplainer(model) if USE_SHAP else None

# ── FastAPI app ────────────────────────────────────────────────────────────
IS_PROD = os.getenv("ENVIRONMENT", "dev") == "production"

app = FastAPI(
    title       = "Phishing URL Detector",
    description = "ML-powered phishing URL detection with SHAP explanations",
    version     = "2.0.0",
    docs_url    = None if IS_PROD else "/docs",
    redoc_url   = None if IS_PROD else "/redoc",
)

# CORS — allow all origins so the React/Vercel frontend can call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["GET", "POST"],
    allow_headers  = ["*"],
)

THRESHOLD_PHISHING   = 0.80
THRESHOLD_SUSPICIOUS = 0.50

# ── request / response schemas ─────────────────────────────────────────────
class CheckRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("url must not be empty")
        return v


class BatchRequest(BaseModel):
    urls: List[str]

    @field_validator("urls")
    @classmethod
    def max_100(cls, v: list) -> list:
        if len(v) > 100:
            raise ValueError("Maximum 100 URLs per batch request")
        return [u.strip() for u in v if u.strip()]


# ── core classifier ────────────────────────────────────────────────────────
def classify(url: str) -> dict:
    feats = extract_features(url)
    X     = pd.DataFrame([feats])[cols]
    score = float(model.predict_proba(X)[0, 1])

    if score >= THRESHOLD_PHISHING:
        verdict = "phishing"
    elif score >= THRESHOLD_SUSPICIOUS:
        verdict = "suspicious"
    else:
        verdict = "safe"

    reasons = []
    if explainer is not None:
        vals = explainer(X).values
        vals = vals[0] if vals.ndim == 2 else vals[0, :, 1]
        top  = sorted(zip(cols, vals), key=lambda t: abs(t[1]), reverse=True)[:5]
        reasons = [
            {
                "feature":     f,
                "value":       feats[f],
                "impact":      round(float(v), 4),
                "description": FEATURE_DESCRIPTIONS.get(f, ""),
            }
            for f, v in top
        ]

    return {
        "url":      url,
        "verdict":  verdict,
        "score":    round(score, 4),
        "reasons":  reasons,
        "features": feats,
    }


# ── routes ─────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    idx = os.path.join(WEB_DIR, "index.html")
    if os.path.exists(idx):
        return FileResponse(idx)
    return HTMLResponse("<h1>Phishing URL Detector API</h1><p>Visit <a href='/docs'>/docs</a></p>")


@app.post("/check")
def check(req: CheckRequest):
    """Classify a single URL — returns verdict, score, SHAP reasons."""
    try:
        return classify(req.url)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/batch")
def batch(req: BatchRequest):
    """Classify up to 100 URLs in one request."""
    results = []
    for url in req.urls:
        try:
            results.append(classify(url))
        except Exception as exc:
            results.append({"url": url, "error": str(exc)})

    summary = {
        "total":      len(results),
        "safe":       sum(1 for r in results if r.get("verdict") == "safe"),
        "suspicious": sum(1 for r in results if r.get("verdict") == "suspicious"),
        "phishing":   sum(1 for r in results if r.get("verdict") == "phishing"),
        "errors":     sum(1 for r in results if "error" in r),
    }
    return {"summary": summary, "results": results}


@app.get("/health")
def health():
    """Model status, version, and performance metrics."""
    return {
        "status":   "ok",
        "model":    bundle["name"],
        "features": len(cols),
        "thresholds": {
            "phishing":   THRESHOLD_PHISHING,
            "suspicious": THRESHOLD_SUSPICIOUS,
        },
        "metrics": bundle.get("metrics", {}),
    }


@app.get("/features")
def list_features():
    """Return all 18 feature names and their plain-English descriptions."""
    return {
        "count": len(cols),
        "features": [
            {"name": f, "description": FEATURE_DESCRIPTIONS.get(f, "")}
            for f in cols
        ],
    }
