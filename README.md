# Phishing URL Detection System
M.Sc. Cyber Security & Cyber Law — Semester 4 Major Project (05CS2401)

---

## Quick Start (3 commands)

```bash
# 1. Create venv and install dependencies
setup.bat          # Windows PowerShell
# OR
bash setup.sh      # Linux / macOS

# 2. Train the model (generates sample data automatically)
python src/train.py

# 3. Start the API
uvicorn api:app --app-dir src --reload --port 8000
```

Then open **http://127.0.0.1:8000** in your browser — the web demo is served automatically.

For the React dashboard: `cd frontend && npm install && npm start`

---

## Project Structure

```
phishing-detector/
├── requirements.txt          # pinned Python dependencies
├── setup.bat / setup.sh      # one-click environment setup
├── data/
│   ├── raw/                  # phishing.csv + legit.csv (download or auto-generated)
│   └── processed/            # dataset.csv (created by prepare_data.py)
├── models/
│   └── model.joblib          # saved best model (created by train.py)
├── reports/
│   ├── model_comparison.csv  # accuracy / precision / recall / F1 / ROC-AUC
│   ├── confusion_matrix.png
│   ├── shap_summary.png
│   └── adversarial_results.csv
├── src/
│   ├── features.py           # URL → 18 numeric features
│   ├── generate_sample_data.py  # synthetic data (replace with real data)
│   ├── prepare_data.py       # merge + clean raw data
│   ├── train.py              # train 3 models, save best
│   ├── shap_report.py        # global SHAP chart
│   ├── adversarial_test.py   # robustness test
│   └── api.py                # FastAPI backend
├── web/
│   └── index.html            # standalone web demo (served by FastAPI)
├── extension/
│   ├── manifest.json         # Chrome Manifest V3
│   ├── popup.html
│   └── popup.js
└── frontend/                 # React dashboard (optional)
    └── src/
        ├── App.jsx
        └── pages/
            ├── CheckerPage.jsx
            ├── BatchPage.jsx
            └── DashboardPage.jsx
```

---

## Step-by-Step Pipeline

| Step | Script | Output |
|------|--------|--------|
| 1 | `python src/generate_sample_data.py` | `data/raw/phishing.csv`, `data/raw/legit.csv` |
| 2 | `python src/prepare_data.py` | `data/processed/dataset.csv` |
| 3 | `python src/train.py` | `models/model.joblib`, `reports/model_comparison.csv`, `reports/confusion_matrix.png` |
| 4 | `python src/shap_report.py` | `reports/shap_summary.png` |
| 5 | `uvicorn api:app --app-dir src --port 8000` | API running at http://127.0.0.1:8000 |
| 6 | `python src/adversarial_test.py` | `reports/adversarial_results.csv` |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET  | `/` | Web demo page |
| POST | `/check` | Classify a single URL |
| POST | `/batch` | Classify up to 100 URLs |
| GET  | `/health` | Model info + metrics |
| GET  | `/features` | List all 18 features |
| GET  | `/docs` | Swagger UI |

### Example

```bash
curl -X POST http://127.0.0.1:8000/check \
  -H "Content-Type: application/json" \
  -d '{"url": "http://paypal-verify.free-login.tk/secure"}'
```

```json
{
  "url": "http://paypal-verify.free-login.tk/secure",
  "verdict": "phishing",
  "score": 0.97,
  "reasons": [
    { "feature": "suspicious_words", "value": 2, "impact": 0.18 },
    { "feature": "host_length",      "value": 28, "impact": 0.12 },
    { "feature": "num_hyphens",      "value": 2,  "impact": 0.09 }
  ]
}
```

---

## Real Data Sources (replace sample data)

| Source | URL | Contains |
|--------|-----|----------|
| PhishTank | phishtank.org | Verified phishing URLs |
| OpenPhish | openphish.com | Phishing feed |
| Tranco    | tranco-list.eu | Top legitimate domains |
| Kaggle    | kaggle.com     | Labelled URL datasets |
| UCI       | archive.ics.uci.edu | Phishing Websites dataset |

> **Bias trap:** use legitimate URLs with full paths (not bare domains), otherwise the model learns  
> "has a path = phishing" and inflates accuracy to 99%.

---

## Browser Extension

1. Open `chrome://extensions`
2. Enable **Developer mode**
3. Click **Load unpacked** → select the `extension/` folder
4. Keep the API running on port 8000
5. Click the toolbar icon on any page → see SAFE / SUSPICIOUS / PHISHING

---

## Libraries (pinned versions from guide)

See `requirements.txt` — all versions match the October 2026 guide specification.

---

## Legal & Ethical Notes

- Do **not** open live phishing pages on your normal machine
- Do **not** send test phishing messages to real people
- Do **not** store users' browsing data
- Cite every dataset and follow its license
- Run the report through the university plagiarism checker before submission
