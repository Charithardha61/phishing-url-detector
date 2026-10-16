"""
start.py
--------
Portable startup script for cloud deployments (Render, Railway, etc.).

1. Generates sample data if raw CSVs are missing.
2. Prepares the dataset.
3. Trains and saves the model.
4. Launches the FastAPI server on $PORT (default 8000).

Usage:
    python start.py
"""

import os
import sys
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = os.environ.get("PORT", "8000")


def run(cmd, **kwargs):
    print(f"\n▶  {' '.join(cmd)}")
    subprocess.run(cmd, check=True, cwd=ROOT, **kwargs)


# ── 1. generate sample data ────────────────────────────────────────────────
if not os.path.exists(os.path.join(ROOT, "data", "raw", "phishing.csv")):
    run([sys.executable, "src/generate_sample_data.py"])

# ── 2. prepare dataset ─────────────────────────────────────────────────────
if not os.path.exists(os.path.join(ROOT, "data", "processed", "dataset.csv")):
    run([sys.executable, "src/prepare_data.py"])

# ── 3. train model ─────────────────────────────────────────────────────────
if not os.path.exists(os.path.join(ROOT, "models", "model.joblib")):
    run([sys.executable, "src/train.py"])

# ── 4. launch server ───────────────────────────────────────────────────────
print(f"\n🚀  Starting server on port {PORT} …\n")
os.execv(
    sys.executable,
    [sys.executable, "-m", "uvicorn", "api:app",
     "--app-dir", "src",
     "--host", "0.0.0.0",
     "--port", PORT],
)
