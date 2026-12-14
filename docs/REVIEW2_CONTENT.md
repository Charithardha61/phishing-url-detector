# Review 2 - Development & Technical Progress (slide content, REAL measured results, updated 14 Dec)
Live site: https://phishing-url-detector-ymk9.onrender.com | Code: https://github.com/Charithardha61/phishing-url-detector (branch v2-rebuild)

## Slide 1 - Title
Explainable ML-Based Phishing URL Detection System - Review 2. T. Charithardha (92500565056). Guide: Dr. Sunil Bajeja.

## Slide 2 - Response to Review 1 feedback
FILL IN the exact comments received: | Review 1 comment | Action taken | Evidence |
Built-in evidence to map them to: real data + bias audit (slide 9) | domain-grouped split, 12 model/feature configurations, calibration, adversarial and fresh-data tests | per-URL SHAP in the UI | live public deployment + Chrome extension | 35 automated tests.

## Slide 3 - Progress vs plan (Table 2.1)
Phases 1-6 COMPLETE (API, thresholds, SHAP, web UI, dashboard, deployment). Phase 7 in progress: error analysis, report, rehearsals.

## Slide 4 - Implemented modules
1 Data pipeline: 5 real sources, canonicalised, deduplicated, class-matched | 2 Features: 18 baseline + 18 extended + stacked character n-gram score (37) | 3 Training: LR/RF/XGBoost x 4 configurations, domain-grouped split, adversarial augmentation, isotonic calibration | 4 FastAPI: validation, 3-tier verdict, SHAP, batch, reputation allow-list, rate limit, security headers | 5 Web UI (PhishGuard): gauge, dark mode, history, batch + CSV, dashboard | 6 Chrome extension (click-only, no browsing history stored) | 7 Evidence scripts: audit, adversarial test, fresh-data test, threshold trade-off, error analysis | 8 35 pytest tests.

## Slide 5 - Architecture and deployment
Browser / Chrome extension -> FastAPI (Render free tier, lean build 193 MB RAM) -> file artifacts (model.joblib ~1 MB, top_domains.txt). Latency ~5-20 ms per request including SHAP.

## Slide 6 - Live demo (2 min)
amazon product -> Safe | google.com -> Safe (reputation note) | secure-login-verify.tk -> Phishing + SHAP bars + "All extracted features" | fake paypal -> Phishing | empty input -> error | batch + CSV | Dashboard | Chrome extension on a real tab | /docs.

## Slide 7 - Datasets (cite all)
Phishing: PhiUSIIL Phishing URL Dataset (Prasad & Chandra) 100,520 | Phishing.Database (M. Krogza) 789k, sampled | OpenPhish free feed 300. Legit: Malicious URLs dataset (M. Siddhartha, Kaggle, CC0) 428,080 benign | Tranco list (domains ranked 10,001-40,000 as legit homepages; top 10,000 held out for testing and used as allow-list). Final balanced set: 40,000 URLs (20,000 per class; 12,359 legit and 11,646 phishing unique domains). Test n = 8,217 (held-out domains).

## Slide 8 - Results (held-out domains)
| Configuration | Model | F1 | ROC-AUC | F1 under evasion attack |
|---|---|---|---|---|
| 18 features | XGBoost | 0.764 | 0.861 | 0.579 |
| 36 features | XGBoost | 0.807 | 0.896 | 0.680 |
| 36 + adversarial training | XGBoost | 0.811 | 0.897 | 0.787 |
| **36 + char n-gram stack + adversarial (selected)** | **XGBoost** | **0.850** | **0.930** | **0.841** |
Calibration (isotonic): expected calibration error 0.024 -> 0.010. Bootstrap 95% confidence intervals: run `python src/error_analysis.py` and paste reports/metrics_ci.csv. ROC/PR curves: reports/roc_pr_curves.png.
Note: an earlier test set with few bare legit homepages gave F1 0.919 - it was too easy; 0.850 is the trustworthy figure.

## Slide 9 - Data bias found and fixed
1 First public dataset's legit URLs were all "https://www.domain" homepages -> 99% by shortcut -> replaced. 2 Formatting artefacts: www. (3% legit vs 14% phishing), trailing slash, letter case (34% legit vs 0% in PhiUSIIL phishing) -> canonicalisation. 3 Classes matched on https/path/length. 4 Fresh-data test exposed 66% false flags on popular homepages -> added Tranco homepages (disjoint ranks) -> 12.9%. Audit tables before/after in reports/.

## Slide 10 - Generalisation to unseen data (fresh-data test)
| Test | Result |
|---|---|
| OpenPhish live feed - a source never trained on (n=300) | 94.3% caught |
| Phishing.Database, URLs not in training (n=3,000) | 92.5% caught |
| Popular homepages wrongly flagged at 0.5 (n=1,000) | 66.1% -> 12.9% |
| Evasion: all five tricks combined | 57.7% -> 81.3% detected |
Threshold tuning: python src/thresholds.py -> choose Safe/Suspicious/Phishing cut-offs from the recall vs false-flag table (record final values here).

## Slide 11 - Technical challenges and solutions
| Challenge | Solution |
|---|---|
| Inflated accuracy from dataset bias | Audit script, new legit sources, canonicalisation, class matching |
| Train/test leakage | Split by registered domain |
| Weakness to query/path padding | Adversarial augmentation (57% -> 84% under attack) |
| Is the n-gram gain real or dataset memorisation? | Fresh-data test on live OpenPhish feed |
| Public-dataset label noise | Error analysis table of confident mistakes (some "legit" URLs are clearly phishing) |
| Slow SHAP / 132 MB model from unlimited forest | Depth-limited forest; XGBoost native TreeSHAP |
| Free web-archive APIs timing out | Static datasets |
| 512 MB hosting limit | Lean deploy build (no shap/matplotlib), 193 MB RAM |
| Python 3.15 / OneDrive broke the environment | Python 3.13 venv outside OneDrive |
| Abuse of a public API | Rate limit, security headers, CSP, input validation |

## Slide 12 - Progress toward outcome and remaining work
Validate/normalise - done | consistent features - done | 3-tier verdict - done | per-URL SHAP - done | reproducible reports - done | live website - done | browser extension - done. Remaining: report chapters, PPT, rehearsals.
Honest limitations: lexical-only (no page content, domain age, certificates); homepage URLs carry little signal; public datasets contain label noise; free hosting sleeps.

## Likely Q&A
1 Why not fetch the page? Safety, latency, cloaking. 2 Why 0.85 and not 99%? Shortcut-free data; I show why 99% was fake. 3 Is the n-gram score memorising? OpenPhish (unseen source) 94% says no. 4 Leakage? Domain-grouped split. 5 Why XGBoost? Best robust score, exact fast TreeSHAP, 1 MB file. 6 Calibration? ECE 0.024 -> 0.010. 7 Zero-day? Lexical patterns, not lists. 8 Weakness? Homepages, evasion, label noise. 9 Privacy? Nothing stored; extension runs only on click. 10 Why an allow-list? Lexical models cannot know brand reputation; shared-hosting platforms excluded. 11 Why these thresholds? Chosen from the recall/false-flag trade-off table. 12 Real use? SOC triage, email gateway, awareness portal.
