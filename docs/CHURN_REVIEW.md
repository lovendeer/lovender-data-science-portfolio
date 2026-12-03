# Independent adversarial review — churn

Reviewed 27 October 2026. Intent: reproduce an educational IBM-sample churn analysis with training-only preprocessing, validation-frozen selection, a single selected-model test evaluation, and aggregate-only public artifacts.

**Verdict: request changes for two public-source packaging boundary issues below.** No incorrect reported metric, training/test fitting leakage, test-driven selection, or exported customer-level prediction was found in the inspected implementation and current churn outputs. The current outputs reproduce. Neither finding below establishes disclosure of real-person PII: the source is a public fictional/synthetic sample.

## Findings requiring correction

### 1. Medium — the documented non-Windows raw-cache fallback is packageable

**Evidence:** `projects/churn/pipeline.py:37–39` defaults to `projects/churn/.cache/churn` when `LOCALAPPDATA` is absent. `projects/churn/.gitignore:5` ignores `.cache/`, but `scripts/package_delivery.py:6,16–28` does not read ignore files and does not exclude `.cache`. The directory exclusion list rejects `data`, not `.cache`; the suffix exclusions do not reject CSVs. Thus an ordinary pipeline run on such a system can cause the entire downloaded CSV, including identifiers and customer rows, to enter the public source archive. The archive assertions at `scripts/package_delivery.py:35–38` would not catch this path either.

**Executed reproduction:** without creating a file or archive, mocked `Path.rglob` and `Path.is_file` to present only the fallback-cache CSV to the real `source_files()` function. It yielded `projects/churn/.cache/churn/Telco-Customer-Churn.csv` as an archive member. This is a verified packaging-policy gap, **not an observed raw CSV in the current Windows workspace**; the current default cache is outside the project.

**Required fix:** exclude `.cache` from source traversal and add a packaging regression test for the fallback location. Prefer an explicit aggregate-artifact allowlist or an additional raw-data/identifier rejection check so a user-supplied `CHURN_CACHE` inside a distributable directory cannot silently bypass the boundary. Do not rely on `.gitignore` to govern this Python filesystem traversal.

### 2. Medium — one actual source identifier is embedded in a packaged test

**Evidence:** `projects/churn/tests/test_pipeline.py:171` embeds an actual identifier from the downloaded CSV as the literal in a negative assertion. `scripts/package_delivery.py:7,16–28` includes this test file in public source. It is therefore false that the entire packaged source contains no raw source identifiers, even though the generated dashboard itself passes that assertion.

**Executed check:** loaded the checksum-verified source identifiers in memory, enumerated the actual `source_files()` candidates, and intersected identifier-shaped strings with the complete source identifier set. Exactly one distinct source identifier was found, in that test at line 171. Scanning handled UTF-8 and BOM-marked UTF-16 files. The identifier is deliberately not repeated in this report.

**Required fix:** remove the literal. The integration test already reads the source CSV at lines 158–159, so it can derive the full identifier set in memory and test for intersection rather than checking one hard-coded example. Extend the check to files selected by `source_files()`, including notebook output and documentation, not just the serialized dashboard. This is a release-policy failure under the requested zero-identifiers rule, not evidence of a real customer privacy incident.

## Verified clean behavior

### Leakage and selection boundaries

- `pipeline.py:84–123` applies deterministic validation/cleaning, not full-sample statistical imputation. Duplicate IDs fail closed. `pipeline.py:196` removes both identifier and target before modeling.
- `pipeline.py:126–139,198–213` creates stratified row partitions and fits each complete sklearn pipeline only on training rows. An instrumented real-data rerun observed exactly three top-level fits: dummy, logistic regression and forest, each on the 4,225 training indices. All three customer-ID sets were mutually disjoint; partition sizes/positive counts reproduced as **4,225/1,121, 1,409/374, 1,409/374**.
- `pipeline.py:214–225` selects by validation AP, maximizes validation F1 over the declared 181-point grid with the highest-cutoff tie-break, and computes permutation importance on validation. The saved trace reproduces **0.495** and validation F1 **0.6494252874**. No refit occurs after selection.
- `pipeline.py:226–236` predicts the selected model on test once and reuses that vector for metrics, fixed bands and subgroup summaries. Instrumentation observed exactly one test `predict_proba` call, from logistic regression; no forest or dummy test prediction was made by `run()`.
- Additional adversarial rerun: fixed split membership, inverted **only test labels**, and left training/validation unchanged. Selected model, cutoff, validation metrics, threshold trace and validation permutation importance were unchanged; final test AP changed. This directly checks that test outcomes do not feed selection.

### Metrics, dummy and shared schema

`pipeline.py:142–178` correctly implements positive-class metrics, `>=` classification, actual-row/predicted-column confusion counts, non-interpolated AP, trapezoidal PR AUC and fixed left-inclusive score bands. Independently recomputed ROC AUC by rank sums, AP by recall increments at distinct scores, PR AUC by trapezoidal integration, Brier score by mean squared probability error, and classification metrics from counts. All agreed with saved values to absolute tolerance **1e-12**:

| Test quantity | Verified value |
|---|---:|
| ROC AUC | 0.8324059004365911 |
| Average precision | 0.6221342943234460 |
| Trapezoidal PR AUC | 0.6210808022416952 |
| Precision | 0.6141975308641975 |
| Recall | 0.5320855614973262 |
| F1 | 0.5702005730659025 |
| Accuracy | 0.7870830376153300 |
| Brier score | 0.1414468814296600 |
| TN / FP / FN / TP | 910 / 125 / 175 / 199 |

The dummy is trained with `strategy="prior"` (`pipeline.py:202,210`), not test prevalence. Its exported metrics are explicitly **validation** metrics (`outputs/findings.json:385–400`); there is no mislabeled dummy test row. As a separate audit reference, constant training-prevalence scores on test give AP **0.2654364798**, ROC AUC **0.5**, accuracy **0.7345635202** and trapezoidal PR AUC **0.6327182399**. The last number is the legitimate degenerate constant-score PR curve, not ranking skill; `README.md:85` explains this distinction. The reported test prevalence AP reference does not require fitting or selecting another test model.

Both actual JSON reports have eight populated charts and four model rows, valid chart keys, finite numeric values and numeric model metrics. They match each other and a fresh rerun after ignoring only `generatedAt`. The saved manifest, full threshold trace and full permutation-importance JSON matched the rerun exactly; both aggregate CSVs and `findings.md` matched byte-for-byte. All six saved SVGs matched their aggregate data and rendering functions when read explicitly as UTF-8. The executed notebook contains six sequentially executed code cells with no saved errors; displayed data and charts are aggregates (`analysis.ipynb:59–67,652–659,973–982,1258–1263,1404–1413`). No customer-level predictions or raw customer tables were found in current churn export files or saved notebook output.

## Executed checks and evidence limits

1. From `projects/churn`, with `PYTHONDONTWRITEBYTECODE=1`: `python -m pytest -q -p no:cacheprovider --basetemp=C:/Users/USER/AppData/Local/Temp/opencode/churn-audit-pytest` — **21 passed in 5.00s**, including the real-cache integration test.
2. From the workspace root, with the same environment setting: `python -m pytest -q -p no:cacheprovider tests/test_dashboard_contract.py -k churn --basetemp=C:/Users/USER/AppData/Local/Temp/opencode/churn-audit-contract` — **1 passed, 3 deselected in 0.02s**. Other projects were deliberately outside this test scope.
3. In-memory audit scripts executed the instrumented real pipeline and held-out-label perturbation using external temporary output directories; verified cache SHA-256, customer-ID partition disjointness, saved artifacts, formulas, schema and package candidates; and exercised the fallback packaging policy with mocks. No project implementation or delivered output was overwritten.
4. Read `outputs/test-results.txt` as UTF-16 and inspected `outputs/coverage.json`. The stored log reports 21 tests and 97% pipeline/100% SVG-helper coverage. **Coverage was not independently re-collected**; the fresh test results above are independent execution evidence.

No archive was generated and the notebook executor was not rerun because both would write deliverables outside the requested report-only scope. Source packaging was assessed through its actual member generator rather than an existing archive. No Git commands were used.

## Non-blocking limitations and positive feedback

- **Historical freeze cannot be proven from current files.** Current control flow and perturbation checks are clean; they do not prove that a developer never changed a configuration after previously viewing test scores. Repeated deterministic reproduction is not a new independent test (`README.md:57`).
- There are **11 shared coarse feature signatures between train and test** in the current split. IDs are distinct, and the project explicitly discloses retained duplicate profiles (`README.md:44`, `pipeline.py:255`). This is not demonstrated duplicate-entity leakage; it limits unseen-profile/household generalization.
- Prediction-time availability, external/temporal validity, calibration, uncertainty and causal retention uplift remain unverified. The project clearly acknowledges these limits and sensitive-attribute/fairness limitations (`pipeline.py:250–258`; `README.md:117–123`). They should not be relabeled as discovered implementation bugs.
- The supplied tests meaningfully cover malformed inputs, deterministic splitting, train-only preprocessing, cutoff ties, known metric values, risk boundaries, checksum tampering and actual pipeline output. They do not currently enforce fit/predict call boundaries or whole-source privacy as strongly as the independent checks above; those would be useful regression additions.
- Strong existing patterns include checksum verification on every cache use, train-fitted preprocessing inside pipelines, validation-only diagnostics, explicit AP-versus-PR-AUC labeling, aggregate-only generated findings, and appropriately qualified licensing/provenance claims.

No author clarification is needed to reproduce the two packaging findings. Correct those boundaries before claiming a zero-identifiers public source release; the measured model results themselves do not require correction based on this review.

## Parent-session remediation, 28 October 2026

Both packaging findings were corrected after this independent review. `.cache` and raw workbook/database formats are excluded; CSV headers with source customer or transaction identifiers are rejected even in custom cache locations. The hard-coded source identifier was replaced with an in-memory set derived from the verified raw cache. `tests/test_packaging.py` exercises cache/custom-path exclusion and scans public-source candidates for source identifier strings. The unified Python test suite passes with these changes. This addendum records remediation by the coordinating agent, not a second independent review.
