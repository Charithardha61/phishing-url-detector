"""Cloud/local launcher: builds missing data + model, then starts the API."""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = os.environ.get("PORT", "8000")


def run(script):
    print(f"\n>>> python {script}", flush=True)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "src", script)], cwd=ROOT)
    if r.returncode:
        sys.exit(r.returncode)


if not os.path.exists(os.path.join(ROOT, "models/model.joblib")) and not os.path.exists(os.path.join(ROOT, "data/raw/phishing.csv")):
    run("generate_sample_data.py")
if not os.path.exists(os.path.join(ROOT, "data/processed/dataset.csv")):
    run("prepare_data.py")
if not os.path.exists(os.path.join(ROOT, "models/model.joblib")):
    run("train.py")

host = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
print(f"\nStarting server on {host}:{PORT}", flush=True)
os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "api:app", "--app-dir", os.path.join(ROOT, "src"),
                          "--host", host, "--port", PORT])
