# Explainable ML-Based Phishing URL Detection System
M.Sc. Cyber Security & Cyber Law - Semester 4 Major Project (05CS2401) - T. Charithardha (92500565056)

Static lexical URL analysis (18 features) -> LR / Random Forest / XGBoost -> Safe / Suspicious / Phishing + per-URL SHAP explanation.
No page is fetched, no database, no external calls.

## Step-by-step setup
```bash
# 1. environment + data + model + tests (Windows: setup.bat | Linux/Mac: bash setup.sh)
python -m venv .venv && .venv\Scripts\activate        # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

# 2. pipeline
python src/generate_sample_data.py   # synthetic data (skip if using real data, see step 3)
python src/prepare_data.py           # clean, dedupe, balance -> data/processed/dataset.csv
python src/train.py                  # trains 3 models -> models/model.joblib + reports/
python src/shap_report.py            # reports/shap_summary.png
python src/adversarial_test.py       # reports/adversarial_results.csv

# 3. REAL data (do this before final numbers; needs internet)
python src/fetch_real_data.py        # OpenPhish + Tranco -> data/raw/*.csv, then repeat prepare_data + train

# 4. test + run
python -m pytest -q tests            # 27 tests
python start.py                      # http://127.0.0.1:8000   (docs at /docs)
```

## API
| Method | Path | Purpose |
|---|---|---|
| POST | /predict | `{"url": "..."}` -> category, probability, SHAP reasons, latency |
| POST | /batch | `{"urls": [...]}` up to 100 |
| GET | /health, /features, /docs, / | model info, 18 features, Swagger, web UI |

## Layout
`src/` features, data, training, SHAP, adversarial test, API | `web/index.html` UI | `tests/` pytest | `reports/` metrics + charts | `docs/` schedule + Review 2 content

## Deploy (Render free tier)
Commit `models/model.joblib` (so no retraining on cold start), push to GitHub, New -> Web Service -> repo (render.yaml is detected). Free tier sleeps after 15 min idle.

## Ethics
Never open live phishing pages on your normal machine. Cite PhishTank / OpenPhish / Tranco and follow their licences.
