#!/usr/bin/env bash
set -e
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip -q && pip install -r requirements.txt
python src/generate_sample_data.py && python src/prepare_data.py && python src/train.py
python -m pytest -q tests
echo "Done. Run: source .venv/bin/activate && python start.py"
