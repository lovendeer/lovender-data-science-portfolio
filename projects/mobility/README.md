# Urban mobility demand

An independently reproducible analysis of Capital Bikeshare demand in Washington, D.C. using the **real UCI Bike Sharing dataset, 2011–2012**. This is an educational portfolio demonstration, not client work or a deployed city forecasting service.

## Question and result

Can yesterday's finalized rental history improve **tomorrow's daily rental-count forecast** over last week's same day?

Yes on this historical holdout: training-only cross-validation selects **Ridge regression, alpha = 100**, with holdout MAE **908.4483 rentals/day**, **25.7459% lower** than weekly seasonal naive. This is an error reduction against a benchmark, **not a measured operational or revenue outcome**. Forecasts are **rolling one-step-ahead**: yesterday's actual count becomes available before predicting today. They are **not** 141 simultaneous forecasts made on August 12.

| Model | Training CV MAE | Holdout MAE | Holdout RMSE | Holdout R² |
|---|---:|---:|---:|---:|
| Weekly seasonal naive | 930.1785 | 1,223.4326 | 1,790.0268 | 0.112915 |
| **Ridge regression** | **664.0073** | **908.4483** | **1,267.5171** | **0.555211** |
| Gradient-boosted trees | 1,009.3338 | 1,161.6130 | 1,625.1903 | 0.268769 |

MAE and RMSE have units of rentals/day; R² is dimensionless. Values above come from `outputs/evaluation.json`, not hand-tuned dashboard examples. Exact unrounded metrics and all prediction series are retained.

## Reproduce

From the repository root, with Python 3.11+:

```powershell
python -m pip install -r projects/mobility/requirements.txt
python projects/mobility/pipeline.py
python -m pytest projects/mobility/tests -q
```

The default download is the [official UCI archive](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip). The official endpoint repeatedly timed out during delivery, so **this delivered run explicitly used a commit-pinned third-party mirror of the UCI CSVs**:

```powershell
python projects/mobility/pipeline.py --mirror --refresh
```

Mirror base: `https://raw.githubusercontent.com/KeithJLZ/UCI-Bike-Sharing-Dataset/f6781459ddfb55e94fc0f984c610a0cd8957b870/` (files `day.csv`, `hour.csv`, `Readme.txt`). The locally assembled cache ZIP is **not the official archive bytes**. `outputs/evaluation.json` and the dashboard record the actual download method, pinned URLs and SHA-256 fingerprints. Subsequent runs reuse that cache and preserve its provenance. Use `--refresh` without `--mirror` to explicitly retry the official archive; use `--output path/to/file.json` to redirect the dashboard output.

For exact package versions in the delivered run, use `requirements-lock.txt` (Python 3.14.0 was used). The main requirements file allows compatible current versions; small numerical differences across BLAS/platform/package versions are possible.

For coverage, run from `projects/mobility` so temporary test files remain in the project:

```powershell
python -m pytest tests --cov=projects.mobility.pipeline --cov-report=term-missing -q
```

### Notebook

Open `analysis.ipynb` in Jupyter with the installed Python kernel. It includes executed quality counts, source hashes, monthly/season/day/weather/working-day tables, hourly-profile SVG, correlations, feature audit, fold boundaries and model results. Re-execute all cells from the project folder or repository root. Notebook output contains **aggregates only**, not copies of source rows.

Headless rerun:

```powershell
python -c "import nbformat; from nbclient import NotebookClient; p='projects/mobility/analysis.ipynb'; n=nbformat.read(p,as_version=4); NotebookClient(n,timeout=180,kernel_name='python3',resources={'metadata':{'path':'projects/mobility'}}).execute(); nbformat.write(n,p)"
```

## Data and attribution

- **Source:** [UCI Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset), Capital Bikeshare hourly and daily rentals, January 1, 2011–December 31, 2012.
- **Citation:** Fanaee-T, H. (2013). *Bike Sharing* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894.
- **Associated paper requested by the archive:** Fanaee-T, H. and Gama, J., *Event labeling combining ensemble detectors and background knowledge*. https://doi.org/10.1007/s13748-013-0040-3.
- **License:** [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/), as stated on the current UCI dataset page. Credit retained here, in the notebook and dashboard. Derived aggregations, feature engineering and model evaluation are this project's transformations.
- **Measured file counts supersede catalog metadata:** UCI's page advertises 17,389 instances; the downloaded `hour.csv` actually contains **17,379** records. This project uses the measured CSV count, not the catalog typo.
- **Season-label discrepancy:** The archive Readme labels codes 1–4 as springer/summer/fall/winter, inconsistent with its calendar dates. Current UCI metadata and observed dates indicate **1 winter, 2 spring, 3 summer, 4 autumn**; EDA uses those names and retains the source codes. Season labels are not forecast predictors.

Delivered CSV fingerprints:

```text
day.csv  a6bcf826782d3c0fbfdcbeead17cd0884185a0dafe8ff10cd48a874ee7ba18be
hour.csv e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f
```

Raw source data live only in ignored `data/`; do not commit them or model binaries. Exported predictions are daily aggregate demand, not person-level records or PII.

## Data-quality audit

| Check | Daily | Hourly |
|---|---:|---:|
| Source rows | 731 | 17,379 |
| Clean rows | 731 | 17,379 |
| Missing cells | 0 | 0 |
| Exact duplicate rows | 0 | 0 |
| Duplicate date / date-hour keys | 0 | 0 |
| Invalid dates | 0 | 0 |
| Negative counts | 0 | 0 |
| `cnt != casual + registered` | 0 | 0 |

There are **0 missing daily dates**, **17,544 expected date-hour slots**, and **165 unrecorded hourly slots**. Nothing is zero-filled: an absent hourly record is not assumed to mean zero demand. Daily totals exactly reconcile with the sum of recorded hourly counts for every date (**0 mismatches**). **0 rows removed, 0 cells imputed**. Validation rejects missing cells, ambiguous keys, invalid ranges and daily gaps rather than silently repairing them. Reconciliation is audited separately because missing hourly slots could legitimately differ from daily totals on a changed source.

## EDA findings

- **3,292,679 recorded rentals**, averaging **4,504.35/day**. Maximum daily demand: **8,714 on 2012-09-15**.
- Working-day demand peaks at **17:00**, while non-working-day demand peaks at **13:00**. The hourly chart shows a commuting-versus-leisure timing difference; these are mean rentals per **recorded** hour.
- Daily totals differ much less than their hourly profiles: **4,584.82/day on 500 working days**, versus **4,330.17/day on 231 non-working days**.
- Summer/code 3 averages **5,644.30/day** over 188 days, versus winter/code 1 **2,604.13/day** over 181 days. Growth and unequal date coverage confound seasonal comparisons.
- Clear/partly-cloudy days average **4,876.79 rentals** (463 days), mist/cloudy **4,035.86** (247), and light rain/snow **1,803.29** (21). Daily category 4 has no observations. These are **same-day descriptive weather associations**, not causal effects or forecast features.
- Same-day Pearson correlations with demand: temperature **0.6275**, apparent temperature **0.6311**, humidity **−0.1007**, windspeed **−0.2345**, working-day flag **0.0612**. Temperature and apparent temperature correlate at **0.9917**. Full matrix and aggregate sample sizes appear in `outputs/eda.json`.

## Forecast design and leakage controls

Rows are indexed by **target date t**, not origin date. Prediction is made after day t−1 is complete:

1. Five demand lags: 1, 2, 7, 14 and 28 days.
2. Three rolling means: 7, 14 and 28 days, each constructed from `cnt.shift(1)`.
3. Seven-day rolling standard deviation, also shifted one day.
4. Known target-day calendar: holiday, working-day, seven weekday indicators, annual sine/cosine and deterministic days-since-start trend.

**21 predictors** total. No same-day `cnt`, `casual`, `registered`, observed temperature/apparent temperature/humidity/windspeed/weather category, future demand or centered/unshifted rolling window. Known holiday/working-day calendar values are treated as available before the target date. EDA-only fields never enter model fitting.

Drop the first **28 warm-up dates** (2011-01-01–2011-01-28), leaving **703 usable target days**. Split the usable sequence at `floor(703 × 0.8)`:

- **Train:** 2011-01-29–2012-08-12, **562 days**.
- **Holdout:** 2012-08-13–2012-12-31, **141 days**.

Five expanding training folds, each with 93 sequential validation days:

| Fold | Training end | Validation start | Validation end |
|---|---|---|---|
| 1 | 2011-05-05 | 2011-05-06 | 2011-08-06 |
| 2 | 2011-08-06 | 2011-08-07 | 2011-11-07 |
| 3 | 2011-11-07 | 2011-11-08 | 2012-02-08 |
| 4 | 2012-02-08 | 2012-02-09 | 2012-05-11 |
| 5 | 2012-05-11 | 2012-05-12 | 2012-08-12 |

The Ridge scaler is fitted inside each fold via sklearn Pipeline. Ridge alphas: 0.1, 1, 10, 100, 1000. Tree grid: max leaves 7/15, learning rate 0.05/0.1, L2 1/10, 150 boosting iterations, no internal randomized early-stopping split, seed 42. Selected tree parameters: 7 leaves, rate 0.05, L2 10. Both learned models use nonnegative clipping identically in CV and final evaluation.

Select the model **including the baseline** with lowest average training-fold MAE. Refit learned estimators once on all training rows, then freeze them. Each validation and holdout prediction uses actual prior-day demand available at that day's forecast cutoff; earlier validation/holdout actuals may enter history, but never the current or a future actual. No multi-step predictions or future observations are fed into the feature pipeline. Holdout scores do not select hyperparameters or model family.

## Artifacts

| Path | Contents |
|---|---|
| `pipeline.py` | Download/cache, auditing, feature engineering, CV, evaluation and JSON export |
| `analysis.ipynb` | Executed, stepwise EDA and forecasting notebook |
| `outputs/eda.json` | Aggregate segment tables and correlation matrix |
| `outputs/evaluation.json` | Exact metrics, CV scores/folds, feature list, quality counts, hashes and environment |
| `outputs/predictions.csv` | All 141 holdout dates: actual, weekly naive, Ridge, trees and CV-selected prediction |
| `../../public/data/mobility.json` | Shared dashboard contract: nine real-data charts, KPIs, evidence, quality and caveats |
| `tests/` | Offline unit and end-to-end tests; synthetic fixtures never populate delivered artifacts |

Dashboard filters, if implemented by the frontend, select **EDA views only**. They do not refit or change fixed held-out model scores. The JSON is safe to expose as a downloadable findings file; it contains small aggregate series, not source/customer-level records.

## Caveats and next steps

- Only two historical years in one metropolitan system. Demand growth and calendar distribution shift limit extrapolation, especially for trees that cannot extrapolate trend well.
- Previous-day finalized counts must be available at the forecast cutoff. A reporting delay would require re-engineering lags and reevaluating the task.
- Observed target-day weather is deliberately excluded. A separately sourced, timestamped historical weather-forecast archive could support a distinct deployable day-ahead experiment; simply adding observed weather would leak information.
- This is a **rolling one-step-ahead benchmark**, not fixed-origin multi-step forecasting, causal weather analysis, fleet allocation optimization or live monitoring.
- Mean absolute error hides extreme disruption days; no prediction intervals or uncertainty calibration are claimed. Before operational use, examine event-day residuals, evaluate additional rolling origins and fit/calibrate an uncertainty model on training data only.
