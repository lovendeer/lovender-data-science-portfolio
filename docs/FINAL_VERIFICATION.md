# Delivery verification — 28 October 2026

## Delivered

- Three Python projects using actual public-source data, each with an executed analytical notebook, tested transformations, reproducibility instructions and aggregate dashboard evidence.
- React portfolio with 24 charts: retail 7, mobility 9, churn 8. Supports chart/table views, exploratory filtering, CSV/JSON exports, source/quality/methodology/limitations and CV download.
- Designed two-page photo CV, photo-free ATS variants, public-safe copies, editable Word files, one-page cover letter, LinkedIn/application copy and interview walkthrough.
- Public-safe source archive, complete private application bundle and prebuilt static website archive.

## Actual checks

| Check | Observed result |
|---|---|
| `python scripts/reproduce.py --mirror` | All three full pipelines ran successfully; retail 541,909 source lines, mobility 17,379 hourly / 731 daily records, churn 7,043 sample customers |
| `python -m pytest -q` | 72 tests passed, including real-data churn integration and packaging regressions |
| `python scripts/generate_cv_test.py` | Six evidence-selection tests passed |
| `python scripts/check_notebooks.py` | 21 executed code cells across three notebooks, no saved cell errors; retail notebook executed in the parent session |
| `npm run build` | Production Vite build passed |
| `python scripts/test_website.py` | All three real dashboards passed at widths 390, 768 and 1440, no browser runtime errors |
| Same website test against the public HTTPS tunnel URL | Passed, including actual PDF download, filters, data tables and exports |
| `scripts/check_accessibility.py` with axe-core | Zero detected WCAG 2 A/AA and 2.1 AA violations in overview, all three dashboards and about, at 390px and 1440px |
| `python scripts/generate_cv.py --verify-office` | Four CV PDFs two pages; four DOCX CVs rendered to two pages with LibreOffice; cover letter one page; portrait only first designed page; ATS variants no images/tables |
| `python scripts/verify_delivery.py` | PDF text/page/privacy checks and DOCX archive validation passed; file hashes and model evidence recorded |
| External route checks | Main page, three dashboard JSON files and public CV HTTP 200; private contact file HTTP 404 |

Automated accessibility checks are not a full WCAG certification. Browser checks used Chromium; full cross-browser and assistive-technology certification is not claimed. Numerical results are reproducible benchmark results, not production business outcomes.

## Measured evidence

- Retail: 524,878 valid purchase lines; 4,338 identified purchasing customers. Selected k=2 RFM K-means; sampled silhouette 0.4251876. This is internal cluster separation, not prediction accuracy.
- Mobility: training-CV-selected Ridge regression, 141 chronological holdout days; MAE 908.4483 rentals/day versus 1,223.4326 seasonal naive, a 25.7459% relative MAE reduction. Rolling one-step-ahead, not a fixed-origin multi-month forecast.
- Churn: validation-selected logistic regression; frozen test ROC AUC 0.8324059, average precision 0.6221343, F1 0.5702006 at validation-selected threshold 0.495. IBM data are fictional sample customers.

## Review findings addressed

1. Corrected Python test-module collisions by using project-qualified imports; excluded generated text logs from test discovery.
2. Excluded raw caches, workbook/database formats and identifier-bearing source CSVs from public packaging; removed a hard-coded source customer ID from a test. Regression tests cover both issues.
3. Corrected CV evidence extraction to report the declared CV-selected Ridge MAE, not an arbitrary final model's RMSE.
4. Darkened low-contrast editorial labels and methodology step numbers, then reran all ten axe page/viewport combinations successfully.
5. Executed the retail notebook that had been left unexecuted when the subagent hit its limit.
6. Disclosed commit-pinned retail and mobility mirror transports after official UCI download failures; no claim of independently verified original-file byte equivalence is made.
7. Removed original CV repository hyperlinks that returned 404, retaining their candidate-supplied project descriptions.

## Publication and runtime limitations

The legacy no-login Vercel endpoint no longer deploys. The delivered public site instead uses a no-account Cloudflare Quick Tunnel serving only `dist/`. This URL requires this computer, the static server and tunnel to remain running; there is no permanence or uptime guarantee. `docs/HOSTING.md` explains durable options and how to restart a temporary preview.

GitHub publication under `lovendeer` is not complete: only `DavidMuthama` is authenticated locally, and the browser was not signed in. No repository was created under an unintended account. The public-safe source ZIP and Pages workflow are ready for the correct account.

Freelance dates and client-specific outcomes were not supplied and have not been invented. Full degree award, completed DataCamp track certification, additional employment years and deployed ML business impact have not been claimed.
