"""FastAPI backend: /predict (+/check alias), /batch, /health, /features, /report, web UI at /."""
import os, re, time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import List, Optional
from urllib.parse import urlparse
import joblib, pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, field_validator
from features import FEATURE_DESCRIPTIONS, normalize_url, extract_features_all, canonicalize_url
from explain import Explainer
from model_io import frame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(ROOT, "models", "model.joblib")
TOP_PATH = os.path.join(ROOT, "data", "reference", "top_domains.txt")
STATE = {}
# Shared hosting / user-content platforms are abused by phishers, so being popular does NOT make them trusted.
SHARED_HOSTS = {"github.io", "weebly.com", "web.app", "firebaseapp.com", "blogspot.com", "wixsite.com", "netlify.app",
                "herokuapp.com", "000webhostapp.com", "pages.dev", "vercel.app", "glitch.me", "repl.co", "wordpress.com",
                "sites.google.com", "docs.google.com", "drive.google.com", "forms.gle", "storage.googleapis.com",
                "azurewebsites.net", "cloudfront.net", "amazonaws.com", "tumblr.com", "weebly.com", "wix.com",
                "carrd.co", "godaddysites.com", "my.id", "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly"}
_SLD = {"co", "com", "org", "net", "gov", "ac", "edu"}


def registered_domain(host):
    l = host.split(".")
    return ".".join(l[-3:]) if len(l) >= 3 and len(l[-1]) == 2 and l[-2] in _SLD else ".".join(l[-2:])


@asynccontextmanager
async def lifespan(app):
    if os.path.exists(MODEL_PATH):
        b = joblib.load(MODEL_PATH)
        STATE.update(bundle=b, explainer=Explainer(b["model"], b["model_name"], b["feature_columns"]))
    STATE["top"] = set(open(TOP_PATH).read().split()) if os.path.exists(TOP_PATH) else set()
    yield


app = FastAPI(title="Explainable Phishing URL Detector", version="2.0.0", lifespan=lifespan)
HITS = defaultdict(deque)
LIMIT = int(os.environ.get("RATE_LIMIT", "60"))      # POST requests per minute per client IP
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST":
        ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
        q, now = HITS[ip], time.time()
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= LIMIT:
            return JSONResponse({"detail": f"Rate limit exceeded ({LIMIT} requests/minute). Please wait a moment."}, status_code=429)
        q.append(now)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["X-Frame-Options"] = "DENY"
    if request.url.path == "/":
        resp.headers["Content-Security-Policy"] = CSP
    return resp


app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class URLInput(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def _valid(cls, v):
        return normalize_url(v)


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
    model_score: Optional[float] = None
    reputation_note: Optional[str] = None
    features: Optional[dict] = None


def _bundle():
    if "bundle" not in STATE:
        raise HTTPException(503, "Model not trained yet. Run: python src/train.py")
    return STATE["bundle"]


def classify(p, th):
    return "Phishing" if p >= th["high"] else "Suspicious" if p >= th["low"] else "Safe"


def reputation(url):
    """Return the registered domain if it is a popular, non-shared-hosting, non-IP, no-'@' domain."""
    p = urlparse(url)
    host = (p.hostname or "").lower()
    if not host or p.username or re.fullmatch(r"[\d.]+|\[.*\]", host):
        return None
    if any(host == d or host.endswith("." + d) for d in SHARED_HOSTS):
        return None
    d = registered_domain(host)
    return d if d in STATE.get("top", ()) else None


def _summary(cat, reasons, note):
    if note:
        return note
    pos = [r for r in reasons if r["direction"] == "phishing"][:3]
    if cat == "Safe":
        return "No strong phishing indicators found in the URL structure."
    names = ", ".join(f"{r['feature']}={r['value']:g}" for r in pos) or "combined weak signals"
    return f"Flagged mainly because of: {names}."


def analyse(url, explain=True):
    b = _bundle(); t0 = time.perf_counter()
    cols = b["feature_columns"]
    X = frame([canonicalize_url(url) if b.get("strip_scheme") else url], cols, b.get("ngram"))   # same pipeline as training
    raw = float(b["model"].predict_proba(X)[0, 1])
    p = float(b["calibrator"].predict([raw])[0]) if b.get("calibrator") is not None else raw
    note = None
    dom = reputation(url)
    if dom and p > 0.20:
        p, note = 0.20, f"{dom} is among the 10,000 most visited domains (reputation allow-list); model score {raw:.2f} was capped."
    cat = classify(p, b["thresholds"])
    reasons = STATE["explainer"].explain(X) if explain else []
    return dict(url=url, category=cat, phishing_probability=round(p, 4), shap_explanation=reasons,
                summary=_summary(cat, reasons, note), latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                model=f"{b['model_name']} ({b.get('feature_set', '')})", model_score=round(raw, 4), reputation_note=note,
                features={c: round(float(v), 4) for c, v in zip(cols, X.iloc[0])} if explain else None)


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
    return {"status": "ok", "model": b["model_name"], "feature_set": b.get("feature_set"), "metrics": b["metrics"],
            "thresholds": b["thresholds"], "n_features": len(b["feature_columns"]),
            "scheme_normalised": b.get("strip_scheme", False), "class_matched": b.get("matched", False),
            "calibration": b.get("calibration"), "reputation_domains": len(STATE.get("top", ())),
            "explainer": STATE["explainer"].mode, "trained_at": b["trained_at"]}


@app.get("/features")
def features():
    cols = STATE["bundle"]["feature_columns"] if "bundle" in STATE else []
    return [{"name": n, "description": FEATURE_DESCRIPTIONS.get(n, "")} for n in cols]


@app.get("/report")
def report():
    out = {}
    for key, fn in (("model_comparison", "model_comparison.csv"), ("adversarial", "adversarial_results.csv"),
                    ("calibration", "calibration.csv")):
        p = os.path.join(ROOT, "reports", fn)
        out[key] = pd.read_csv(p).round(4).to_dict("records") if os.path.exists(p) else []
    return out


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(ROOT, "web", "index.html"))
