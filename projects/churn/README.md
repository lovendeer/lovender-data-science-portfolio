# Customer churn — leakage-aware classification

An independently reproducible portfolio analysis of **7,043 IBM fictional/synthetic sample customers**. This is a methodological teaching project, **not** a live-operator study, client deployment, or claim of commercial retention uplift.

## Reproduce

From the repository root, with Python 3.14 (the measured environment):

```powershell
python -m pip install -r projects/churn/requirements.txt
python projects/churn/pipeline.py
```

Run tests from this project directory to keep coverage artifacts local:

```powershell
cd projects/churn
python -m pytest -q --cov=pipeline --cov-report=term-missing
python execute_notebook.py
```

`execute_notebook.py` uses `nbclient` to execute every notebook cell and saves the executed notebook. It calls the same tested pipeline; there is no hidden second implementation. Notebook cells display aggregate tables and SVG charts only.

On Windows the default raw cache is `%LOCALAPPDATA%/Temp/opencode/churn/Telco-Customer-Churn.csv`. Set `CHURN_CACHE` before starting Python, or pass `--cache PATH` to the pipeline. On other systems the default is a locally ignored `.cache/churn` directory. Initial execution requires internet; subsequent runs work offline with the verified cache. Cache bytes are checked against the pinned SHA-256 on every run. A mismatch fails closed. Do not silently repin a changed upstream file.

The CSV URL and digest are recorded in `SOURCE_ATTRIBUTION.md` and `outputs/manifest.json`. Runtime Python/package versions, seed, split membership hashes, fixed hyperparameters, cleaning counts, and training imputation median are logged. The selected pipeline uses one computational thread for deterministic forest results. Small floating-point differences can still occur across platforms/BLAS implementations; `generatedAt` intentionally changes between runs.

## Questions

1. How does observed sample churn differ by tenure, contract, internet service and payment method?
2. Does a trained ranker beat a no-skill prevalence baseline on a held-out partition?
3. What false-positive/false-negative trade-off follows from a validation-only classification cutoff?

The association questions are **not causal**: shorter contracts or particular payment methods may reflect tenure, pricing, selection and other unmeasured characteristics.

## Data quality and feature boundary

The public source has 21 columns: one identifier, one target and **19 candidate predictors**.

- Exactly 7,043 input and cleaned rows; 1,869 churn positives (**26.54%**), 5,174 negatives.
- Strip surrounding whitespace. Validate the exact schema, allowed values in 17 categorical columns (including the label), finite/nonnegative numeric values, and integer tenure within this sample's 0–72 month range.
- Check phone/internet markers for consistency; zero inconsistent service rows.
- Zero exact duplicate rows and zero duplicate IDs. Exact duplicates would be removed; conflicting same-ID rows would fail rather than leak across partitions.
- Distinct IDs with identical coarse profiles are retained: **40 repeated feature-only signatures** and **22 repeated non-ID rows including the label** (counts beyond each first occurrence). They do not prove duplicate entities; a row split does not guarantee novel feature-profile or household generalization.
- **11 blank `TotalCharges` strings**, all at tenure zero, become missing values—not zero bills and not dropped customers. No malformed nonblank numeric values are silently accepted. TotalCharges median imputation is learned **only from train**; in this run the median is **1,373.625**. Median imputation preserves these rows but may be poor for brand-new customers; a domain-validated treatment would be needed in practice.
- `customerID` is used only for integrity checks and is **never a predictor or exported row-level value**. `Churn` maps No→0, Yes→1.
- Gender and senior status remain in the teaching benchmark, not as a recommended production feature policy. See fairness limitations below.

## Evaluation protocol

Seed **42**, stratified **60/20/20** random split (rounding to 4,225 / 1,409 / 1,409 rows). Positive counts: 1,121 / 374 / 374. All partitions are disjoint by row and customer ID. This is not a temporal test: the CSV has no event timestamps.

Each estimator is an sklearn `Pipeline`: training-median imputation and standard scaling for the three continuous variables; training-fitted one-hot encoding for categorical predictors with unseen-category handling. There is no full-data imputation, scaling, resampling, test-set tuning or target-derived feature. No class weighting or oversampling is applied; imbalance is handled through metric choice and a validation-only cutoff, not disguised as balanced data.

Compare a training-prevalence dummy classifier, logistic regression (`C=1`, `max_iter=2000`), and random forest (250 trees, minimum leaf size 5, sqrt feature sampling). These are fixed demonstration configurations, not exhaustive hyperparameter optimization.

**Select by validation average precision**, then select the winning model's threshold by maximum validation F1 on a prespecified 181-point grid from 0.05 to 0.95 (step 0.005; ties take the highest cutoff). Freeze both without retraining. Compute a single probability vector on the test set and reuse it for all final summaries. Re-running this deterministic pipeline does not constitute a new independent test; no decision may be changed in response to its held-out results.

Full-sample EDA is generated after the selection decisions are frozen. It describes the supplied sample rather than providing independent confirmatory evidence. Permutation importance uses **validation only**, five repeats, and AP decrease for a whole raw column. Correlated features can substitute for one another; importance is not a causal driver score.

## Measured model comparison

Validation metrics below use threshold **0.5** for comparability. AP, not F1, selects the model.

| Model | Validation ROC AUC | Validation AP | Validation F1 at 0.5 |
|---|---:|---:|---:|
| Training-prevalence dummy | 0.5000 | 0.2654 | 0.0000 |
| **Logistic regression** | **0.8599** | **0.6777** | **0.6416** |
| Random forest | 0.8546 | 0.6679 | 0.5763 |

Logistic regression wins; validation-only cutoff **0.495**. The final test contains **1,409 customers**, including **374 positives**:

| Frozen test metric | Value |
|---|---:|
| ROC AUC | 0.8324059 |
| Average precision (AP) | 0.6221343 |
| Trapezoidal PR AUC | 0.6210808 |
| Precision | 0.6141975 |
| Recall | 0.5320856 |
| F1 | 0.5702006 |
| Accuracy | 0.7870830 |
| Brier score (lower is better) | 0.1414469 |
| Test positive prevalence / no-skill AP baseline | 0.2654365 |

**AP and trapezoidal PR AUC are different calculations.** AP is the non-interpolated weighted mean precision over recall increments. The prevalence baseline applies to AP/random ranking (in expectation), not automatically to every trapezoidal interpolation. In particular a constant-score dummy has a degenerate PR curve whose trapezoidal area is 0.6327 here despite no ranking skill; that is why selection uses AP, not trapezoidal PR AUC. ROC AUC measures ranking across classes; precision/recall/F1 depend on the frozen cutoff. Accuracy alone hides class imbalance: predicting every customer non-churn achieves 73.46% on this split.

Confusion matrix, actual rows / predicted columns, positive class = Yes:

| | Predicted No | Predicted Yes |
|---|---:|---:|
| Actual No | 910 (TN) | 125 (FP) |
| Actual Yes | 175 (FN) | 199 (TP) |

The final cutoff identifies 199 of 374 churn cases while raising 125 false alarms. There is no cost model or business acceptance threshold, and no implied financial uplift.

## Measured descriptive findings

- Tenure 0–12 months: **47.44%** churn (1,037/2,186), versus **9.51%** at 49–72 months (213/2,239).
- Month-to-month: **42.71%** (1,655/3,875), versus **2.83%** on two-year contracts (48/1,695).
- Fiber-optic: **41.89%** (1,297/3,096), DSL **18.96%** (459/2,421), no internet **7.40%** (113/1,526).
- Electronic check: **45.29%** (1,071/2,365), compared with **15.24%** for automatic credit-card payment (232/1,522).

These are unadjusted full-sample associations, not reasons for churn. A randomized retention intervention would be required to establish whether a particular offer reduces churn.

### Observed test risk bands

Fixed illustrative bands, not thresholds optimized on test:

| Score band | Customers | Churned | Observed churn | Mean predicted score |
|---|---:|---:|---:|---:|
| Low (<20%) | 711 | 52 | 7.31% | 6.40% |
| Medium (20–<50%) | 380 | 125 | 32.89% | 34.15% |
| High (≥50%) | 318 | 197 | 61.95% | 64.40% |

The 50% risk-band boundary is illustrative and differs from the classification cutoff 0.495. Bands are not a calibration certification or a guarantee of future individual risk. No customer lists or row predictions are saved.

## Fairness and operational limitations

Exploratory test recall is **52.66% female vs 53.89% male** and **50.00% non-senior vs 61.76% senior**. Group prevalences differ (e.g. senior 42.68% vs non-senior 23.25%); no equality or causal-discrimination conclusion follows from those numbers. Senior test n=239, and no intersectional uncertainty analysis is supplied. Aggregate group counts and precision/recall/F1 are in findings JSON. No group threshold tuning occurs.

Before operational use, assess lawful feature inclusion, sensitive-attribute proxies, gender/senior exclusion sensitivity, intersectional error disparities, calibrated probabilities, group-specific impact and intervention harms. This project does not certify fairness or regulatory compliance.

Other limits: fictional provenance; undated snapshot; contemporaneous predictors may not precede churn; one seeded split; no confidence intervals or external/out-of-time validation; no nested CV, survival analysis, deployment, drift monitoring, real retention test, ROI estimate or causal inference. F1 optimization assumes neither intervention costs nor contact capacity. Leakage-resistant code is not proof of deployment-time data availability.

## Artifacts

- `pipeline.py` — complete download → cleaning → train → validation selection → frozen evaluation → aggregate export.
- `analysis.ipynb` — executed narrative notebook with aggregate EDA, validation comparison, confusion-matrix visualization and risk-band chart.
- `execute_notebook.py` — portable notebook execution helper.
- `tests/test_pipeline.py` — cleaning, invalid inputs, split integrity/reproducibility, train-only preprocessing, threshold selection, metric values, risk boundaries, checksum tampering and full-pipeline contract tests.
- `outputs/manifest.json` — source hash, byte count, versions, seed, split hashes, cleaning and hyperparameters.
- `outputs/findings.json`, `outputs/findings.md` — measured report, metrics, associations and caveats.
- `outputs/validation_thresholds.json`, `outputs/validation_permutation_importance.json` — decision/interpretability evidence.
- `outputs/test_confusion_counts.csv`, `outputs/test_risk_buckets.csv` — aggregate-only chart tables.
- `outputs/*.svg` — notebook-generated aggregate EDA charts, an actual 2×2 confusion matrix and fixed risk-band chart.
- `outputs/coverage.json`, `outputs/test-results.txt` — observed verification evidence: 21 tests pass; pipeline coverage 97%, SVG helper coverage 100% (CLI-only statements excluded by test execution, not coverage configuration).
- `../../public/data/churn.json` — shared dashboard contract; finite JSON values, no raw customer records. EDA filters do **not** change held-out model scores.
- `SOURCE_ATTRIBUTION.md` — exact links and qualified licensing/provenance evidence.

Raw CSVs and model binaries are intentionally absent from the project. IBM's repository provides an Apache-2.0 license for its code pattern, but no separate CSV-specific grant was found in the checked sources; see attribution before reuse.
