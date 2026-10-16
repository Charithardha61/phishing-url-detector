"""
start.py  —  Cloud startup script (Render / Railway / any PaaS)
Finds Python/pip automatically, trains the model, then starts the server.
"""
import os
import sys
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = os.environ.get("PORT", "8000")

# sys.executable is always the correct python binary on any platform
PY = sys.executable
print(f"Python binary : {PY}")
print(f"Python version: {sys.version}")
print(f"Working dir   : {ROOT}")
print(f"PORT          : {PORT}")


def run(args):
    print(f"\n>>> {' '.join(args)}")
    sys.stdout.flush()
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode != 0:
        print(f"ERROR: command exited with code {result.returncode}")
        sys.exit(result.returncode)


# ── Step 1: generate raw data if missing ──────────────────────────────────
phish_csv = os.path.join(ROOT, "data", "raw", "phishing.csv")
if not os.path.exists(phish_csv):
    print("\n==> Generating sample data...")
    run([PY, os.path.join(ROOT, "src", "generate_sample_data.py")])

# ── Step 2: prepare dataset if missing ────────────────────────────────────
dataset = os.path.join(ROOT, "data", "processed", "dataset.csv")
if not os.path.exists(dataset):
    print("\n==> Preparing dataset...")
    run([PY, os.path.join(ROOT, "src", "prepare_data.py")])

# ── Step 3: train model if missing ────────────────────────────────────────
model = os.path.join(ROOT, "models", "model.joblib")
if not os.path.exists(model):
    print("\n==> Training model (this takes ~60 seconds)...")
    run([PY, os.path.join(ROOT, "src", "train.py")])

# ── Step 4: start uvicorn using the same Python executable ────────────────
print(f"\n🚀  Starting server on 0.0.0.0:{PORT} ...\n")
sys.stdout.flush()

os.execv(PY, [
    PY, "-m", "uvicorn", "api:app",
    "--app-dir", os.path.join(ROOT, "src"),
    "--host", "0.0.0.0",
    "--port", PORT
])
