# Retail & Customer Intelligence

**An end-to-end, reproducible customer analytics portfolio project by Lovender Kweyu.**
This is an educational demonstration using a real public dataset, not a client engagement or a deployed CRM system. It connects transaction-quality accounting, exploratory sales analysis, RFM segmentation, cohort retention and evaluated unsupervised learning to a small public dashboard export.

## Business questions

1. How do gross purchases differ from a signed ledger that includes cancellations and adjustments?
2. How do monthly demand, country concentration and invoice-value distributions shape sales planning?
3. Which identified customers are recent, frequent, high-value or potentially lapsed?
4. Do first-observed purchase cohorts return in subsequent months?
5. Does log-scaled RFM exhibit useful internal cluster separation, and what does that evidence **not** establish?

## Data, attribution and license

- **Dataset:** [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), Daqing Chen (2015).
- **Persistent citation:** [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33).
- **Original download:** <https://archive.ics.uci.edu/static/public/352/online+retail.zip>.
- **License:** [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Credit the original dataset when reusing this analysis; this project's transformations are documented below.
- **Population:** 541,909 transaction lines from a UK-based non-store retailer, 1 December 2010–9 December 2011. The business sells giftware and includes wholesale-like buyers. Monetary fields are in pounds sterling (GBP).
- **Input columns:** `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`. UCI counts six features plus two ID fields; clustering derives three RFM features. These are transaction lines, **not** 541,909 orders or customers.
- The downloader validates ZIP CRC, records archive and workbook SHA-256 hashes, and checks the full workbook's expected row count. `outputs/findings.json` retains provenance and exact library versions used for the measured run. The raw ZIP, workbook and cache metadata live under ignored `data/raw/`; no raw data, customer-level features or fitted model binary are published.

## Reproduce

The pipeline uses Python 3.11+ syntax. The exact measured environment is CPython 3.14 with scientific package versions in `requirements-analysis.lock.txt` and `outputs/findings.json`; some pinned package versions may require a newer interpreter than the syntax minimum. `requirements.txt` provides bounded compatibility ranges plus optional notebook/test tools. The scientific lock is an environment snapshot, not an all-transitive dependency lock.

```powershell
# From the repository root; optionally activate your virtual environment first.
python -m pip install -r projects/retail/requirements.txt
python projects/retail/pipeline.py
python -m pytest projects/retail/tests -q
```

For coverage, the module-based form from the project directory is more portable:

```powershell
cd projects/retail
python -m pytest tests -q --cov=pipeline --cov-fail-under=80 --cov-report=term-missing --cov-report=json:outputs/coverage.json
```

The first run downloads approximately 23 MB and reads the full XLSX workbook with `openpyxl`. Later runs reuse the ZIP (the workbook is reconstructed locally); `--refresh` explicitly redownloads it and can recover a corrupted cache. Optional `--cache`, `--output` and `--dashboard` arguments accept custom paths. The production pipeline requires no notebook server, external API key or private data access. Tests use small synthetic edge cases and mocked HTTP, not live downloads; an additional artifact test checks the real full-data exports when present.

**Delivered transport:** the official UCI ZIP was truncated in this environment, so this run explicitly used the commit-pinned workbook mirror recorded in `outputs/findings.json`. Its workbook contains all 541,909 expected lines; schema, ZIP CRC and analytical accounting were checked. Byte equivalence to an independently downloaded official workbook was not established. The mirror is a disclosed transport fallback, not an additional independent dataset. To reproduce that route use `python projects/retail/pipeline.py --mirror`; `--mirror --refresh` redownloads it. Existing mirror caches preserve this provenance. A fresh checkout without `--mirror` first attempts the official source.

### Notebook

`analysis.ipynb` is an executable walkthrough, not an unconnected static screenshot. It imports the same functions, audits row partitions, rebuilds outputs, and adds exploratory charts, descriptive statistics, cohort heatmaps and discussion. It intentionally displays aggregates only. Run all cells from `projects/retail`, or execute noninteractively:

```powershell
python -c "import nbformat; from nbclient import NotebookClient; p='analysis.ipynb'; n=nbformat.read(p,as_version=4); NotebookClient(n,timeout=600,kernel_name='python3',resources={'metadata':{'path':'.'}}).execute(); nbformat.write(n,p)"
```

The checked-in notebook includes computed outputs. Re-execution updates the shared dashboard file and findings with the same analysis; timestamps naturally differ.

## Accounting policy: no silent return removal

`clean_transactions()` assigns each original row to **exactly one** sequential partition:

1. Exact duplicates across all eight original fields (keep first).
2. Invalid/unparseable dates, coerced explicitly to missing timestamps.
3. Nonfinite/unparseable quantities or prices, or missing/empty invoice/stock identifiers.
4. Nonpositive prices: zero-price promotional items and negative-price adjustments do not represent normal purchase revenue.
5. Zero quantities.
6. Returns/adjustments: invoice IDs beginning with `C`, case-insensitively, **or** negative quantity. Their signed value is `-abs(quantity × price)`, so an anomalous positive-quantity cancellation cannot inflate sales.
7. Remaining positive purchases.

These partitions must sum to 541,909. Additional quality counts (such as missing customer IDs) overlap those partitions and should **not** be summed into the partition total. Missing descriptions are retained: they are not needed for the reported aggregates. Missing customer IDs are retained for sales EDA and excluded only from customer-level analysis. Numeric customer identifiers are normalized to strings without an Excel `.0` suffix; no identity is imputed.

**Gross purchase revenue** sums valid positive purchases. **Return/adjustment value** is the positive magnitude of the negative ledger. **Net signed ledger** is gross minus that deduction. Not every negative line is a matched product return, and some adjustments are excluded by the price policy, so this is **not audited recognized revenue, margin, or a true product return rate**. Positive shipping, service and manual lines are retained; the totals are transaction-value measures rather than merchandise-only sales. No original-invoice matching or tax inference is attempted. Exact duplicates can be legitimate identical line items; their removal is a disclosed modeling assumption.

## Analytical design

### EDA

- Monthly gross purchases, return/adjustment deductions, net ledger and distinct purchase invoices.
- All-country totals retained in CSV; top ten displayed in the dashboard.
- Basket = distinct positive purchase invoice. Value bands are left-inclusive: `[0,50)`, `[50,100)`, `[100,250)`, `[250,500)`, `[500,1000)`, `[1000,5000)`, `[5000,∞)`. Median, p90, p95 and p99 are recorded; large values are not arbitrarily winsorized away.
- Decimal monetary output is rounded for display; the analysis uses floating-point GBP amounts. Small binary floating-point residues should be interpreted to the nearest penny, not as accounting discrepancies.

### RFM and business segments

Only customers with at least one valid purchase enter RFM. Snapshot = one calendar day after the latest valid purchase date across the dataset. `Recency` is elapsed calendar days since the customer's latest purchase, `Frequency` counts distinct invoice IDs, and `Monetary` sums **gross observed purchase spend**, not net spend or predicted lifetime value.

Tie-preserving average percentile ranks create scores from 1 to 5; low recency is preferable. Deterministic labels are assigned in this order:

| Segment | Rule |
|---|---|
| Champions | R ≥ 4, F ≥ 4 and M ≥ 4 |
| At-risk repeat | R ≤ 2 and F ≥ 3 |
| Recent low-frequency | R ≥ 4 and F ≤ 2 |
| Loyal / repeat | Remaining F ≥ 3 |
| Occasional / lapsed | Remaining customers |

These are operational heuristics, not verified personas, churn labels or causal claims. Percentile ties mean five equally sized groups are neither guaranteed nor desired.

### K-means

- Features: `log1p(Recency, Frequency, Monetary)` followed by `StandardScaler`.
- Candidate k = 2–6, `random_state=42`, `n_init=20`; a single numerical thread reduces platform-dependent variation.
- Fit on all identified purchase customers. Compare silhouette on the **same seeded sample of up to 2,000 customers** for every candidate; retain inertia, Davies–Bouldin and Calinski–Harabasz diagnostics for all k.
- Select the highest sampled silhouette in that declared candidate set. Lower Davies–Bouldin and higher Calinski–Harabasz are complementary checks, not extra validation sets.
- Retain cluster-level customer counts, median RFM, gross spend totals and customer/revenue shares. Cluster labels use observed median recency and frequency, not invented marketing meaning.

There is no target label, classification accuracy, ROC-AUC, held-out forecast error or supervised baseline. Selection and evaluation use the same historical observation window: silhouette measures internal separation only. Selection can favor broad k=2 partitions and is not proof of campaign usefulness. Before deployment, test time-window/seed stability, heavy-returner net value, extreme wholesalers, contact permissions and randomized campaign incrementality.

### Cohorts

First-observed valid purchase month defines a customer's cohort. Retention at age `t` is the fraction of that initial cohort making at least one valid purchase at month age `t`; it is not cumulative retention or a survival probability. Month 0 equals one. Unobserved future cells are `null`, while observed no-purchase cells are zero. December 2010 is left-censored; December 2011 is a partial observation month. Neither establishes true customer acquisition dates.

## Artifacts and publication boundary

| Artifact | Purpose |
|---|---|
| `pipeline.py` | Download/cache, cleaning, EDA, customer analytics, clustering, finite JSON export |
| `analysis.ipynb` | Executed analytical narrative with exploratory plots |
| `tests/test_pipeline.py`, `tests/test_exports.py` | Cleaning/aggregation edge cases, determinism, provenance/cache and export contract |
| `outputs/findings.json` | Full aggregate findings, row accounting, model diagnostics, hashes and environment |
| `outputs/findings.md` | Computed findings with methodological caveats |
| `outputs/monthly.csv` | Gross, net, deductions and purchase invoices by month |
| `outputs/countries.csv` | Full country-level gross sales and order distribution |
| `outputs/rfm_segments.csv` | Heuristic segment counts and gross spend |
| `outputs/basket_distribution.csv` | Invoice-value bands |
| `outputs/cluster_selection.csv` | k=2–6 diagnostics |
| `outputs/cluster_profiles.csv` | Cluster-level medians and shares, never individual customers |
| `outputs/cohort_retention.csv` | Cohort counts and observed monthly repurchase fractions |
| `../../public/data/retail.json` | Common dashboard contract plus audit, cohort and provenance extensions |

The dashboard exports small aggregates only. Its filters can change displayed EDA views; they do not retrain models or alter the archived evaluation scores. No customer identifiers, phone numbers, contact details, original transactions or private client data appear in published outputs.

## Decision recommendations (hypotheses to test)

1. Reconcile unmatched adjustments before using net ledger totals for formal financial reporting.
2. Improve consent-aware customer-ID coverage before promising individualized customer intelligence.
3. Validate frequent/high-spend segments with stakeholders and test relevant outreach against randomized holdouts.
4. Separate wholesale-like accounts from ordinary retail buyers before imposing common basket or campaign thresholds.
5. Monitor complete calendar months and compare cohorts only at jointly observed ages.

These recommendations are not claims of achieved retention uplift, saved costs, increased revenue or production deployment.
