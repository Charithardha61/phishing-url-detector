# Review 2 - Development & Technical Progress (slide content, REAL measured results)

## Slide 1 - Title
Explainable ML-Based Phishing URL Detection - Review 2. T. Charithardha (92500565056). Guide: Dr. Sunil Bajeja.

## Slide 2 - Response to Review 1 feedback
FILL IN with the exact comments received (one row each): | Review 1 comment | Action taken | Evidence |
Built-in answers you can map them to:
- Dataset realism -> four real sources + bias audit (slide 9).
- Evaluation rigour -> split by registered domain (no leakage), 6 model/feature combinations, calibration check, adversarial test.
- Explainability -> per-URL SHAP bars in the UI.
- Deployment -> live public URL (slide 5), 31 automated tests.

## Slide 3 - Progress vs plan (Table 2.1)
Phases 1-6 COMPLETE (API, thresholds, SHAP, web UI, dashboard). Phase 7 (testing/robustness) in progress: adversarial retraining, error analysis, report finalisation.

## Slide 4 - Implemented modules
1 Data pipeline (4 sources, clean, dedupe, canonicalise, balance, class-match) | 2 Feature engine: 18 baseline + 18 extended = 36 lexical features | 3 Training suite: LR / RF / XGBoost on both feature sets, domain-grouped split, calibration check | 4 FastAPI: validation, 3-tier verdict, SHAP, batch, reputation allow-list, /report | 5 Web UI: Check, Batch (CSV export), Dashboard, History, About | 6 31 pytest tests | 7 Adversarial test + data audit scripts.

## Slide 5 - Architecture, code, live site
Browser -> FastAPI -> file artifacts (model.joblib, top_domains.txt). ~1,500 lines Python/JS. GitHub: https://github.com/Charithardha61/phishing-url-detector (branch v2-rebuild). Live: <your Render URL>.

## Slide 6 - Live demo (2 min)
amazon product -> Safe | google.com -> Safe (reputation note) | secure-login-verify.tk -> Phishing + SHAP bars | IP + paypal -> Phishing | empty input -> error | batch of 5 + CSV download | Dashboard tab.

## Slide 7 - Datasets (cite all)
Phishing: PhiUSIIL Phishing URL Dataset (Prasad & Chandra, UCI/Kaggle) 100,520 URLs; Phishing.Database (M. Krogza, active links) 789k, sampled 20k; OpenPhish free feed 300. Legit: Malicious URLs dataset (M. Siddhartha, Kaggle, CC0) 428,080 benign. Final balanced set: 38,294 URLs (19,147 per class), 8,571 legit / 9,841 phishing unique domains.

## Slide 8 - Results (held-out domains; test n = 7,876)
| Features | Model | F1 | ROC-AUC |
|---|---|---|---|
| 18 baseline | Logistic Regression | 0.658 | 0.766 |
| 18 baseline | Random Forest | 0.799 | 0.882 |
| 18 baseline | XGBoost | 0.797 | 0.884 |
| 36 extended | Logistic Regression | 0.716 | 0.807 |
| 36 extended | Random Forest | 0.841 | 0.914 |
| **36 extended** | **XGBoost (selected)** | **0.851** | **0.919** |
Extended features add about +5 F1 points. Calibration (isotonic): Brier 0.1127 -> 0.1122, ECE 0.042 -> 0.037. Latency ~5-18 ms per request incl. SHAP (target < 100 ms). Top SHAP features: tld_length, path_entropy, hyphen_count, url_entropy, longest_digit_run.
Say clearly: lexical-only, no page content, no domain age, so ~85% F1 is expected; commercial systems add reputation and content signals.

## Slide 9 - Data bias found and fixed (key engineering contribution)
1. First public dataset's legit URLs were 100% "https://www.domain" homepages (no paths) -> models scored 99% by shortcut -> replaced the legit source.
2. Formatting artefacts: "www." 3% legit vs 14% phishing; bare homepage without trailing slash 0.1% vs 8.8%; upper-case letters 34% legit vs 0% in PhiUSIIL phishing (dataset lowercased) -> canonicalised all URLs (scheme, www, trailing slash, lower-case).
3. Classes matched on https / path / length mix; audit table before vs after saved in reports/.
Honest limitation: residual source differences cannot be excluded without a single-source dataset.

## Slide 10 - Robustness (held-out phishing URLs still caught)
| Attack | Detected |
|---|---|
| none | 80.9% |
| force HTTPS | 80.9% |
| strip lure words | 78.9% |
| swap abused TLD -> .com | 79.2% |
| pad benign path | 80.0% |
| append benign query | 57.3% |
| all five combined | 57.7% |
Finding: query-string padding is the main weakness -> adversarial retraining (in progress).

## Slide 11 - Technical challenges & solutions
| Challenge | Solution |
|---|---|
| Inflated accuracy from dataset bias | Audit script, new legit source, canonicalisation, class matching |
| Train/test leakage | Split by registered domain |
| Slow SHAP / 132 MB model from unlimited Random Forest | Depth-limited forest (same accuracy, 6x faster, 20x smaller) |
| Python 3.15 and OneDrive broke the environment | Python 3.13 venv outside OneDrive |
| Free web archives (Common Crawl, Internet Archive) timing out | Switched to static datasets |
| Popular domains scored Suspicious (lexical-only) | Reputation allow-list; shared-hosting platforms never trusted |
| 512 MB free hosting limit | Lean deploy build; native XGBoost TreeSHAP (179 MB RAM) |
| Report vs code mismatches | /predict canonical (/check alias); Python 3.12/3.13; removed unused npm/JWT config |

## Slide 12 - Progress toward proposed outcome & remaining plan
(a) validate/normalise - done | (b) consistent features - done (36) | (c) Safe/Suspicious/Phishing - done | (d) per-URL SHAP - done | (e) reproducible reports - done | (f) live website - done 12 Dec. Remaining: adversarial retraining, error analysis, report/PPT, rehearsals. See docs/SCHEDULE.md.

## Likely Q&A
1 Why not fetch the page? Safety, latency, cloaking. 2 Why XGBoost? Best F1/AUC, exact TreeSHAP. 3 Why only ~85%? Lexical-only + honest data; shortcut-free. 4 Is 99% possible? Yes on biased data - and I showed why not to trust it. 5 Leakage? Domain-grouped split. 6 Why 0.30/0.70? Configurable; calibrated probabilities. 7 Zero-day? Generalises on lexical patterns, not lists. 8 Weakness? Evasion (slide 10). 9 Privacy? Inference local; nothing stored. 10 Short URLs? Out of scope (cannot expand without fetching). 11 Why allow-list? Lexical models cannot know brand reputation; shared hosts excluded. 12 Real-world use? SOC triage, email gateway, awareness portal.
