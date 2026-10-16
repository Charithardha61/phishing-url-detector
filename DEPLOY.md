# Deploying the Phishing URL Detector — Live Website

## ✅ Local preview (already running)

Open **http://127.0.0.1:8000** in your browser — the full website is live right now.

---

## 🌐 Deploy to Render.com (free, no credit card)

Render hosts Python web services for free. Your site will be at  
`https://phishing-detector.onrender.com` (or similar).

### Step 1 — Install Git

1. Download from **https://git-scm.com/download/win** and install (all defaults).
2. Open a new PowerShell and run: `git --version` — should print `git version 2.x`.

### Step 2 — Push to GitHub

```powershell
cd "C:\Users\chari\OneDrive\Desktop\phishing-detector"

# Initialise repo (first time only)
git init
git add .
git commit -m "Initial commit: Phishing URL Detector"

# Create a repo on github.com (click New Repository, name it phishing-detector, leave it empty)
# Then push:
git remote add origin https://github.com/YOUR_USERNAME/phishing-detector.git
git branch -M main
git push -u origin main
```

### Step 3 — Create a free Render service

1. Go to **https://render.com** → Sign Up with your GitHub account.
2. Click **New → Web Service**.
3. Connect your **phishing-detector** GitHub repo.
4. Render auto-detects `render.yaml`. Settings will be:
   - **Environment:** Python 3
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `python start.py`
5. Click **Create Web Service**.
6. Wait ~3–5 minutes for the first deploy (it installs libs + trains the model).
7. Your live URL appears at the top: `https://phishing-detector-xxxx.onrender.com`

### Step 4 — (Optional) Set a custom domain

In Render → Settings → Custom Domain → add your domain and follow the DNS instructions.

---

## 🚀 Alternative: Railway.app (also free)

1. Go to **https://railway.app** → New Project → Deploy from GitHub.
2. Select your repo. Railway detects the `Procfile` automatically.
3. Set environment variable: `ENVIRONMENT=production`.
4. Done — same URL format.

---

## 🔧 After deploy — update the frontend API URL

If you deploy the React dashboard separately (e.g. on Vercel), edit  
`frontend/src/pages/CheckerPage.jsx` and change the fetch URL from `/check`  
to your full Render URL: `https://phishing-detector-xxxx.onrender.com/check`.

The standalone `web/index.html` is served by the same FastAPI server,  
so it works automatically with no changes.

---

## 📋 What your live site includes

| Page | URL | What it does |
|------|-----|--------------|
| Web demo | `/` | Full 4-tab UI (Check, Batch, Dashboard, About) |
| API docs | `/docs` | Interactive Swagger UI |
| Health   | `/health` | Model name, metrics, thresholds |
| Features | `/features` | All 18 features with descriptions |
| Check    | `POST /check` | Single URL → verdict + SHAP reasons |
| Batch    | `POST /batch` | Up to 100 URLs at once |

---

## ⚠️ Free tier note

Render free services **spin down after 15 minutes of inactivity**.  
The first request after sleep takes ~30 seconds (cold start = retrain model).  
Upgrade to the Starter plan ($7/month) to keep it always-on.
