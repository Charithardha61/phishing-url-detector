# Review 2 - Development & Technical Progress (slide content)

Numbers below are from the current build on SYNTHETIC data (12,000 URLs). Replace with real-data results after 11 Dec.

## Slide 1 - Title
Explainable ML-Based Phishing URL Detection - Review 2. T. Charithardha (92500565056), Guide: Dr. Sunil Bajeja.

## Slide 2 - Response to Review 1 feedback
FILL IN with the exact comments you received. Use this format, one row per comment:
| Review 1 comment | Action taken | Evidence |
Likely themes and honest answers already built into the project:
- "Is the dataset real?" -> data pipeline + `fetch_real_data.py` for OpenPhish/PhishTank/Tranco; bias trap (legit URLs need paths) handled.
- "Is it just accuracy?" -> group-by-domain split, 5 metrics, confusion matrix, adversarial robustness test.
- "Why explainability?" -> per-URL SHAP bars in UI.
- "Deployment?" -> FastAPI + Render config + public URL.

## Slide 3 - Progress vs plan (Table 2.1)
Phases 1-4 complete (as in report) -> Phase 5 (API, thresholds, SHAP) COMPLETE -> Phase 6 (web UI) COMPLETE -> Phase 7 (testing) in progress. Real-data retraining = current task.

## Slide 4 - Implemented modules
1 Data pipeline (clean, dedupe, conflict removal, balance) | 2 FeatureExtractor, 18 features | 3 Training suite LR/RF/XGB | 4 FastAPI: validation, 3-tier verdict, TreeSHAP, batch | 5 Web UI: check, batch, about | 6 Tests: 27 pytest | 7 Adversarial test script.

## Slide 5 - Architecture & code
Three tiers: browser -> FastAPI -> file artifacts (model.joblib). ~850 lines Python/JS. GitHub: <your repo link>. Structure: src/ web/ tests/ reports/ docs/.

## Slide 6 - Live demo (2 min)
1. google.com -> Safe. 2. `http://secure-login-verify.tk/update` -> Phishing, SHAP bars. 3. real Google login URL -> Safe despite "signin" (shows non-linear model). 4. empty input -> error banner. 5. batch of 5.

## Slide 7 - Preliminary results (synthetic data, held-out domains, n_test = 2,440)
| Model | Acc | Prec | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Logistic Regression | 0.9557 | 0.9431 | 0.9587 | 0.9509 | 0.9915 |
| Random Forest | 0.9906 | 0.9890 | 0.9899 | 0.9895 | 0.9992 |
| **XGBoost (selected)** | **0.9918** | 0.9899 | 0.9917 | **0.9908** | **0.9996** |
Latency: ~4-6 ms per request end-to-end including SHAP (target < 50 ms). Top global SHAP features: domain_length, suspicious_word_count, digit_ratio, dot_count, slash_count.
SAY CLEARLY: these are synthetic-data numbers; real-data numbers will be lower and are the ones that matter.

## Slide 8 - Testing (Table 6.1 updated)
TC-01..TC-07 PASS (now automated: 27 pytest cases covering features, API, validation, batch, latency, UI served). TC-08 frontend: PASS after Phase 6 (add screenshots).

## Slide 9 - Robustness (adversarial test, held-out phishing URLs)
| Attack | Still detected |
|---|---|
| none | 99.2% |
| force HTTPS | 99.0% |
| swap abused TLD -> .com | 98.9% |
| append benign query | 98.8% |
| strip lure words | 61.5% |
| pad benign path | 66.1% |
| all five combined | 14.7% |
Honest finding: purely lexical models are evadable; motivates future WHOIS/TLS enrichment (Ch. 9) and adversarial retraining.

## Slide 10 - Technical challenges & solutions
| Challenge | Solution |
|---|---|
| Accuracy inflated by "has path = phishing" bias | Legit URLs with paths; overlap cases (real login pages, https phishing) |
| Train/test leakage (same domain in both) | GroupShuffleSplit by registered domain |
| SHAP/XGBoost version incompatibility risk | Explainer falls back to native XGBoost `pred_contribs` (exact TreeSHAP) |
| Train-serve skew | feature_columns stored in model.joblib; one `extract_features` used everywhere |
| Garbage input / XSS | Pydantic validator (empty, whitespace, non-http, >2048, bad host); UI uses textContent |
| Free-host false positives (e.g. weebly.com flagged in synthetic data) | Need real legit free-hosting samples; planned retrain |
| Render free tier cold start | Commit trained model; no retrain at boot |
| Report vs code mismatches (/check vs /predict, Python 3.11/3.12/3.13, unused npm build, JWT) | Aligned: /predict canonical (/check alias), Python 3.12, removed unused config |

## Slide 11 - Progress toward proposed outcome
(a) validate/normalise URLs - done | (b) 18 consistent features - done | (c) Safe/Suspicious/Phishing - done | (d) per-URL SHAP - done | (e) reproducible reports - done | remaining: real-data retraining, deployment URL, final report.

## Slide 12 - Remaining plan to 22 Dec -> see docs/SCHEDULE.md

## Likely Q&A
1. Why not fetch the page? Safety, latency, cloaking. 2. Why XGBoost? Best F1/AUC, exact TreeSHAP. 3. Why 0.30/0.70? Configurable; tune on validation set for cost of FP vs FN. 4. Are 99% results believable? No - synthetic; see real data. 5. How does it handle zero-day? Generalises on lexical patterns, not a list. 6. Weakness? Evasion (slide 9). 7. Data leakage? Group split. 8. Why SHAP, not feature_importances_? Local, per-URL. 9. Privacy? Fully local. 10. Short URLs (bit.ly)? Out of scope: can't expand without fetching. 11. IDN/homograph? Future work. 12. How would it be used? SOC triage / email gateway / awareness portal.
