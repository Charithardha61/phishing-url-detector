# Work schedule: Wed 9 Dec -> Tue 22 Dec 2026 (Review 2)

| Date | Day | Goal | Done when |
|---|---|---|---|
| 9 Dec | Wed | Project built from scratch, tests pass, pushed to GitHub | `pytest` = 27 pass, repo public/private link works |
| 10 Dec | Thu | Run locally on your PC; fetch REAL data (OpenPhish, PhishTank, Tranco; add legit URLs WITH paths) | data/raw/*.csv real, >= 10k rows/class |
| 11 Dec | Fri | Re-run prepare_data + train on real data; record new metrics | model_comparison.csv + confusion matrix from real data |
| 12 Dec | Sat | SHAP global report + inspect false positives/negatives; tune lure words / TLD list | shap_summary.png, 10 FP/FN analysed |
| 13 Dec | Sun | Adversarial test on real model; harden (e.g. add features or retrain with augmented URLs) | adversarial_results.csv before vs after |
| 14 Dec | Mon | TC-08 frontend test, screenshots (safe / suspicious / phishing / error), UI polish | 6 screenshots saved |
| 15 Dec | Tue | Deploy to Render; test live URL, /health, /docs | public URL works |
| 16 Dec | Wed | Update report: Ch.5-6 status, Table 6.1 (add TC-08..TC-12), Gantt, fix /predict vs /check wording | report v2 draft |
| 17 Dec | Thu | Build Review 2 PPT from docs/REVIEW2_CONTENT.md | 12-14 slides done |
| 18 Dec | Fri | Record 2-min demo video (backup if internet fails); rehearsal 1 with timer | video file + 10-min run-through |
| 19 Dec | Sat | Meet guide: show demo, collect feedback; fix issues | guide sign-off notes |
| 20 Dec | Sun | Q&A prep (see list in REVIEW2_CONTENT.md); rehearsal 2 | can answer all 12 questions |
| 21 Dec | Mon | FREEZE: no code changes; final test run, plagiarism check, PDF + PPT + zip backups (USB + cloud) | everything in 3 places |
| 22 Dec | Tue | REVIEW 2 | |

Rule: if a day slips, drop UI polish (14 Dec) first; never drop real data (10-11 Dec).
