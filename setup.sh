#!/usr/bin/env bash
set -e

echo "============================================================"
echo "  Phishing URL Detection System  -  One-Click Setup"
echo "  M.Sc. Cyber Security & Cyber Law  (05CS2401)"
echo "============================================================"
echo ""

# ── Find Python ────────────────────────────────────────────────────────────
PYEXE=""
for candidate in python3.13 python3.12 python3.11 python3 python; do
    if command -v "$candidate" &>/dev/null; then
        VER=$("$candidate" -c "import sys; print(sys.version_info[:2])")
        echo "Found: $candidate  ($VER)"
        PYEXE="$candidate"
        break
    fi
done

if [ -z "$PYEXE" ]; then
    echo "ERROR: Python 3.11+ not found. Install from https://www.python.org/"
    exit 1
fi

# ── Virtual environment ─────────────────────────────────────────────────────
echo ""
echo "[1/4] Creating virtual environment (.venv) ..."
if [ -d ".venv" ]; then
    echo "      .venv already exists - skipping."
else
    "$PYEXE" -m venv .venv
fi

echo "[2/4] Activating and upgrading pip ..."
source .venv/bin/activate
python -m pip install --upgrade pip --quiet

echo "[3/4] Installing dependencies ..."
pip install numpy pandas scikit-learn xgboost shap joblib matplotlib \
    tldextract fastapi uvicorn pydantic httpx \
    python-whois dnspython requests

echo "[4/4] Verifying ..."
python -c "import sklearn, xgboost, shap, fastapi; print('All libraries OK')"

echo ""
echo "============================================================"
echo "  Setup complete!  Next steps:"
echo "============================================================"
echo ""
echo "  1.  source .venv/bin/activate"
echo "  2.  python src/train.py"
echo "  3.  uvicorn api:app --app-dir src --reload --port 8000"
echo "  4.  Open http://127.0.0.1:8000"
echo ""
