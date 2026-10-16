#!/usr/bin/env bash
set -o errexit

echo "==> Installing Python dependencies..."
pip install -r requirements.txt

echo "==> Generating sample data..."
python3 src/generate_sample_data.py

echo "==> Preparing dataset..."
python3 src/prepare_data.py

echo "==> Training model..."
python3 src/train.py

echo "==> Build complete!"
