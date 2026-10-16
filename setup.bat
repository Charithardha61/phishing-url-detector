@echo off
setlocal

echo ============================================================
echo   Phishing URL Detection System  -  One-Click Setup
echo   M.Sc. Cyber Security ^& Cyber Law  (05CS2401)
echo ============================================================
echo.

REM ── Locate Python 3.13 (system install, nothing else) ───────────────────
set "PYEXE=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python313\python.exe"

if not exist "%PYEXE%" (
    echo Looking for Python in PATH ...
    where python >nul 2>&1
    if errorlevel 1 (
        echo.
        echo ERROR: Python 3.13 not found.
        echo Download from https://www.python.org/downloads/
        pause & exit /b 1
    )
    set "PYEXE=python"
)

echo [1/4] Python found: %PYEXE%
"%PYEXE%" --version

REM ── Create virtual environment ───────────────────────────────────────────
echo.
echo [2/4] Creating isolated virtual environment (.venv) ...
if exist ".venv" (
    echo       .venv already exists - skipping creation.
) else (
    "%PYEXE%" -m venv .venv
    if errorlevel 1 (
        echo ERROR: Could not create virtual environment.
        pause & exit /b 1
    )
)

REM ── Upgrade pip ──────────────────────────────────────────────────────────
echo.
echo [3/4] Upgrading pip ...
call .venv\Scripts\activate
python -m pip install --upgrade pip --quiet

REM ── Install all dependencies ─────────────────────────────────────────────
echo.
echo [4/4] Installing dependencies (may take 2-4 minutes) ...
pip install numpy pandas scikit-learn xgboost shap joblib matplotlib ^
    tldextract fastapi uvicorn pydantic httpx ^
    python-whois dnspython requests
if errorlevel 1 (
    echo ERROR: Installation failed. Check your internet connection.
    pause & exit /b 1
)

REM ── Verify ───────────────────────────────────────────────────────────────
echo.
echo Verifying installation ...
python -c "import sklearn, xgboost, shap, fastapi; print('All libraries OK')"
if errorlevel 1 (
    echo WARNING: Some libraries may be missing.
)

echo.
echo ============================================================
echo   Setup complete!  Next steps:
echo ============================================================
echo.
echo   1.  .venv\Scripts\activate
echo   2.  python src\train.py          (trains the model ~30 sec)
echo   3.  uvicorn api:app --app-dir src --reload --port 8000
echo   4.  Open http://127.0.0.1:8000 in your browser
echo.
echo   React dashboard (optional):
echo     cd frontend ^&^& npm install ^&^& npm start
echo.
pause
endlocal
