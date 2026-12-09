@echo off
setlocal
echo === Phishing URL Detector - one-click setup ===
where py >nul 2>&1 && (set "PY=py -3") || (set "PY=python")
%PY% --version || (echo Python 3.11+ not found. Install from python.org & pause & exit /b 1)
if not exist .venv ( %PY% -m venv .venv || (echo venv failed & pause & exit /b 1) )
call .venv\Scripts\activate
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt || (echo Install failed & pause & exit /b 1)
python src\generate_sample_data.py
python src\prepare_data.py
python src\train.py
python -m pytest -q tests
echo.
echo Setup complete. Start the app with:  .venv\Scripts\activate  then  python start.py
echo Open http://127.0.0.1:8000
pause
