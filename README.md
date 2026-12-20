# PhishGuard - Explainable ML-Based Phishing URL Detection System
M.Sc. Cyber Security & Cyber Law, Semester 4 Major Project (05CS2401) - T. Charithardha (92500565056), Marwadi University.
Guide: Dr. Sunil Bajeja.

**Live demo:** https://phishing-url-detector-ymk9.onrender.com (free hosting: the first request after idle can take up to a minute)
**API docs:** `/docs` | **Status:** `/health`

PhishGuard classifies a URL as **Safe / Suspicious / Phishing** from the URL text alone (no page is ever fetched, nothing is stored)
and explains every verdict with SHAP feature contributions.

## Results (held-out domains, 8,217 test URLs)
| Configuration (XGBoost) | F1 | ROC-AUC | F1 under evasion attack |
|---|---|---|---|
| 18 baseline features | 0.764 | 0.861 | 0.579 |
| 36 extended features | 0.807 | 0.896 | 0.680 |
| + adversarial training | 0.811 | 0.897 | 0.787 |
| **+ character n-gram stacking (deployed)** | **0.850** | **0.930** | **0.841** |

Generalisation: 94.3% of a live OpenPhish feed (a source never trained on) and 92.5% of unseen Phishing.Database URLs are caught;
false flags on popular homepages fell from 66% to 13% after adding Tranco homepages. Cut-offs (chosen from the recall / false-flag
trade-off): Safe < 0.45 <= Suspicious < 0.75 <= Phishing. Isotonic calibration lowered the expected calibration error from 0.024 to 0.010.

## Architecture
Browser or Chrome extension -> FastAPI (validation, canonicalisation, features, model, calibration, reputation allow-list, SHAP)
-> file artifacts (`models/model.joblib`, `data/reference/top_domains.txt`). No database.

## Quick start (uses the trained model that is committed)
```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python start.py                   # http://127.0.0.1:8000
python -m pytest -q tests         # 35 tests
```

## Rebuild everything from raw data
Raw datasets are not stored in the repo (size and licences). Download them and place them in `data/raw/`:
1. PhiUSIIL Phishing URL Dataset (Prasad & Chandra) -> `data/raw/kaggle.csv`
2. Malicious URLs dataset (Manu Siddhartha, Kaggle, CC0) -> `data/raw/legit_src.csv`
```bash
python src/import_kaggle.py data/raw/kaggle.csv --tag phiusiil --url-col URL --label-col label --legit 1 --phish 0 --phish-only
python src/import_kaggle.py data/raw/legit_src.csv --tag malurls --url-col url --label-col type --legit benign --phish phishing --legit-only
python src/fetch_reference.py              # Tranco: allow-list + extra legit homepages
python src/fetch_real_data.py              # + OpenPhish + Phishing.Database, caps each source
python src/prepare_data.py --strip-scheme --match
python src/audit_data.py                   # bias audit (must say OK)
python src/train.py                        # 12 model runs, picks the most robust, calibrates, saves the bundle
python src/thresholds.py --set 0.45 0.75   # data-driven cut-offs
```
Evidence scripts: `src/shap_report.py`, `src/adversarial_test.py`, `src/fresh_test.py` (unseen data), `src/error_analysis.py`
(confidence intervals, ROC/PR, worst errors), `src/thresholds.py` (trade-off table). Outputs go to `reports/`.

## API
| Method | Path | Purpose |
|---|---|---|
| POST | `/predict` | `{"url": "..."}` -> verdict, probability, SHAP reasons, all features, latency |
| POST | `/batch` | up to 100 URLs |
| GET | `/health`, `/features`, `/report`, `/docs` | model info, feature list, evaluation tables, Swagger |

Safeguards: input validation, rate limit (60 POST/min/IP), security headers and CSP on the page.

## Chrome extension
`chrome://extensions` -> Developer mode -> Load unpacked -> choose `extension/`. It runs only when you click the icon.

## Deployment (Render free tier)
`render.yaml` + `requirements-deploy.txt` (lean build, ~190 MB RAM). Branch `v2-rebuild`; see `DEPLOY.md`.

## Data sources and citations
PhiUSIIL Phishing URL Dataset (Prasad & Chandra); Phishing.Database (M. Krogza); OpenPhish free feed; Malicious URLs dataset
(M. Siddhartha, Kaggle, CC0); Tranco top-sites list. Follow each source's licence.

## Limitations
Lexical analysis only (no page content, domain age or certificates); bare homepages carry little signal; public datasets contain
some label noise; free hosting sleeps when idle.

## Ethics
Never open live phishing pages on a normal machine. Do not send test phishing messages to real people. The service stores no URLs
or browsing data.
