# Deploying the live website (Render, free tier)

1. Make sure these are committed and pushed to GitHub (branch v2-rebuild):
   models/model.joblib, data/reference/top_domains.txt, web/index.html, render.yaml, requirements-deploy.txt, start.py
2. render.com -> sign in with GitHub -> New -> Web Service -> pick the repo and branch `v2-rebuild`.
3. Render reads render.yaml (build: pip install -r requirements-deploy.txt, start: python start.py). Click Create.
4. After ~5 minutes open https://<your-name>.onrender.com and test  /  /health  /docs
5. Free tier sleeps after 15 min idle (first request then takes ~30-60 s). Open the site 5 minutes before any demo.

The deploy build omits shap/matplotlib/pytest to fit the 512 MB free tier. Explanations stay exact because
XGBoost's native TreeSHAP (pred_contribs) is used. If the deployed model is a Random Forest, add `shap==0.54.1`.
