"""UCI bike demand: audited EDA and leakage-safe rolling day-ahead evaluation.

Run from anywhere: python projects/mobility/pipeline.py
Only cached source data are ignored; derived evidence is intentionally retained.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import platform
import zipfile

import numpy as np
import pandas as pd
import requests
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import make_scorer, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
SOURCE_URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"
SOURCE_PAGE = "https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset"
MIRROR = "https://raw.githubusercontent.com/KeithJLZ/UCI-Bike-Sharing-Dataset/f6781459ddfb55e94fc0f984c610a0cd8957b870/"
# Current UCI metadata and the actual calendar boundaries agree. The archive
# Readme's 'springer/summer/fall/winter' labels are inconsistent with its dates.
SEASONS = {1: "Winter (1)", 2: "Spring (2)", 3: "Summer (3)", 4: "Autumn (4)"}
WEATHER = {1: "Clear / partly cloudy", 2: "Mist / cloudy", 3: "Light snow / rain", 4: "Heavy rain / snow"}


def write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, allow_nan=False), encoding="utf-8")


def download_data(refresh: bool = False, mirror: bool = False) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Read exact archive members in memory; never extract arbitrary paths."""
    cache = ROOT / "data" / "bike-sharing.zip"
    manifest = ROOT / "data" / "download.json"
    if refresh or not cache.exists():
        if mirror:
            files = {}
            for name in ("day.csv", "hour.csv", "Readme.txt"):
                response = requests.get(MIRROR + name, timeout=(10, 30))
                response.raise_for_status()
                files[name] = response.content
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for name, content in files.items():
                    archive.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), content)
            payload = stream.getvalue()
            download = {"download_method": "Pinned third-party mirror of UCI CSVs; locally assembled cache ZIP, not official archive bytes",
                        "download_urls": [MIRROR + name for name in files], "mirror_commit": "f6781459ddfb55e94fc0f984c610a0cd8957b870",
                        "reason": "Official UCI ZIP endpoint timed out during delivery; mirror explicitly requested."}
        else:
            response = requests.get(SOURCE_URL, timeout=(10, 30))
            response.raise_for_status()
            payload = response.content
            download = {"download_method": "Official UCI archive", "download_urls": [SOURCE_URL]}
        # Validate the archive before replacing a previously valid cache.
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            archive.getinfo("day.csv")
            archive.getinfo("hour.csv")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(payload)
        write_json(manifest, download)
    payload = cache.read_bytes()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        daily_bytes = archive.read("day.csv")
        hourly_bytes = archive.read("hour.csv")
    provenance = {"url": SOURCE_URL, "archive_sha256": hashlib.sha256(payload).hexdigest(),
                  "day_csv_sha256": hashlib.sha256(daily_bytes).hexdigest(),
                  "hour_csv_sha256": hashlib.sha256(hourly_bytes).hexdigest()}
    provenance.update(json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"download_method": "Existing cache; origin not recorded"})
    return pd.read_csv(io.BytesIO(daily_bytes)), pd.read_csv(io.BytesIO(hourly_bytes)), provenance


def clean_data(raw_day: pd.DataFrame, raw_hour: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    day, hour = raw_day.copy(), raw_hour.copy()
    quality = {"daily_raw_rows": len(day), "hourly_raw_rows": len(hour),
               "daily_missing_cells": int(day.isna().sum().sum()),
               "hourly_missing_cells": int(hour.isna().sum().sum()),
               "daily_exact_duplicates": int(day.duplicated().sum()),
               "hourly_exact_duplicates": int(hour.duplicated().sum())}
    day["dteday"] = pd.to_datetime(day["dteday"], format="%Y-%m-%d", errors="coerce")
    hour["dteday"] = pd.to_datetime(hour["dteday"], format="%Y-%m-%d", errors="coerce")
    quality["daily_invalid_dates"] = int(day.dteday.isna().sum())
    quality["hourly_invalid_dates"] = int(hour.dteday.isna().sum())
    quality["daily_duplicate_dates"] = int(day.dteday.duplicated().sum())
    quality["hourly_duplicate_timestamps"] = int(hour.duplicated(["dteday", "hr"]).sum())
    quality["daily_negative_counts"] = int((day.cnt < 0).sum())
    quality["hourly_negative_counts"] = int((hour.cnt < 0).sum())
    quality["daily_component_mismatches"] = int((day.cnt != day.casual + day.registered).sum())
    quality["hourly_component_mismatches"] = int((hour.cnt != hour.casual + hour.registered).sum())
    quality["invalid_hour_values"] = int((~hour.hr.between(0, 23)).sum())
    quality["daily_weather_out_of_range"] = int((~day.weathersit.between(1, 4)).sum())
    quality["hourly_weather_out_of_range"] = int((~hour.weathersit.between(1, 4)).sum())
    quality["daily_normalized_weather_out_of_range"] = int((~day[["temp", "atemp", "hum", "windspeed"]].apply(lambda x: x.between(0, 1))).sum().sum())
    # Fail closed instead of silently imputing labels or dropping ambiguous dates.
    invalid = {key: value for key, value in quality.items() if key not in {"daily_raw_rows", "hourly_raw_rows"} and value}
    if invalid:
        raise ValueError(f"Source data failed validation: {invalid}")
    day = day.sort_values("dteday").reset_index(drop=True)
    hour = hour.sort_values(["dteday", "hr"]).reset_index(drop=True)
    expected_days = pd.date_range(day.dteday.min(), day.dteday.max())
    quality["missing_daily_dates"] = len(expected_days.difference(day.dteday))
    if quality["missing_daily_dates"]:
        raise ValueError("Daily date gaps make row-based lags unsafe")
    quality["expected_hour_slots"] = len(expected_days) * 24
    quality["missing_hour_slots"] = quality["expected_hour_slots"] - len(hour)
    hourly_sums = hour.groupby("dteday").cnt.sum().reindex(day.dteday).to_numpy()
    quality["daily_hourly_total_mismatches"] = int((hourly_sums != day.cnt.to_numpy()).sum())
    quality.update(daily_clean_rows=len(day), hourly_clean_rows=len(hour), rows_removed=0,
                   cells_imputed=0, missing_hours_imputed=0)
    return day, hour, quality


def build_features(day: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Rows indexed by TARGET day t; each demand feature uses <= t-1 only."""
    if not day.dteday.is_monotonic_increasing or day.dteday.duplicated().any():
        raise ValueError("Features require unique chronological dates")
    frame = day[["dteday", "cnt"]].copy()
    columns = []
    for lag in (1, 2, 7, 14, 28):
        name = f"lag_{lag}"
        frame[name] = day.cnt.shift(lag)
        columns.append(name)
    for window in (7, 14, 28):
        name = f"rolling_mean_{window}"
        frame[name] = day.cnt.shift(1).rolling(window).mean()
        columns.append(name)
    frame["rolling_std_7"] = day.cnt.shift(1).rolling(7).std()
    frame["trend_days"] = (day.dteday - day.dteday.iloc[0]).dt.days
    frame["holiday"] = day.holiday
    frame["workingday"] = day.workingday
    frame["annual_sin"] = np.sin(2 * np.pi * day.dteday.dt.dayofyear / 365.25)
    frame["annual_cos"] = np.cos(2 * np.pi * day.dteday.dt.dayofyear / 365.25)
    columns += ["rolling_std_7", "trend_days", "holiday", "workingday", "annual_sin", "annual_cos"]
    for weekday in range(7):
        name = f"weekday_{weekday}"
        frame[name] = (day.dteday.dt.dayofweek == weekday).astype(int)
        columns.append(name)
    return frame.dropna().reset_index(drop=True), columns


def chronological_split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not frame.dteday.is_monotonic_increasing or frame.dteday.duplicated().any():
        raise ValueError("Split requires unique chronological dates")
    boundary = int(len(frame) * 0.8)
    if boundary < 5 or boundary == len(frame):
        raise ValueError("Too few observations for chronological split")
    return frame.iloc[:boundary].copy(), frame.iloc[boundary:].copy()


def regression_metrics(actual, predicted) -> dict[str, float]:
    actual, predicted = np.asarray(actual), np.asarray(predicted)
    if not np.isfinite(actual).all() or not np.isfinite(predicted).all():
        raise ValueError("Metrics require finite inputs")
    return {"MAE": float(mean_absolute_error(actual, predicted)),
            "RMSE": float(np.sqrt(mean_squared_error(actual, predicted))),
            "R2": float(r2_score(actual, predicted))}


def clipped_mae(actual, predicted) -> float:
    """Apply the same nonnegative prediction rule in tuning and final evaluation."""
    return float(mean_absolute_error(actual, np.maximum(predicted, 0)))


def date_range_info(frame: pd.DataFrame) -> dict:
    return {"start": str(frame.dteday.iloc[0].date()), "end": str(frame.dteday.iloc[-1].date()), "rows": len(frame)}


def fit_models(frame: pd.DataFrame, columns: list[str]) -> tuple[list[dict], pd.DataFrame, dict]:
    train, test = chronological_split(frame)
    splitter = TimeSeriesSplit(n_splits=5)
    folds = [{"fold": i + 1, "train": date_range_info(train.iloc[a]), "validation": date_range_info(train.iloc[b])}
             for i, (a, b) in enumerate(splitter.split(train))]
    results = []
    predictions = pd.DataFrame({"date": test.dteday.dt.strftime("%Y-%m-%d"), "actual": test.cnt,
                                "seasonal_naive": test.lag_7})
    baseline_cv = [mean_absolute_error(train.iloc[b].cnt, train.iloc[b].lag_7) for _, b in splitter.split(train)]
    results.append({"name": "Weekly seasonal naive", "metrics": regression_metrics(test.cnt, test.lag_7),
                    "cvMAE": float(np.mean(baseline_cv)), "cvFoldMAE": list(map(float, baseline_cv)),
                    "params": {"lag_days": 7}, "predictionKey": "seasonal_naive",
                    "note": "Predict target day using its observed demand seven days earlier."})
    candidates = [
        ("Ridge regression", "ridge", make_pipeline(StandardScaler(), Ridge()),
         {"ridge__alpha": [0.1, 1.0, 10.0, 100.0, 1000.0]}),
        ("Gradient-boosted trees", "tree", HistGradientBoostingRegressor(random_state=42, max_iter=150, early_stopping=False),
         {"max_leaf_nodes": [7, 15], "learning_rate": [0.05, 0.1], "l2_regularization": [1.0, 10.0]})]
    for name, key, model, grid in candidates:
        search = GridSearchCV(model, grid, cv=splitter, scoring=make_scorer(clipped_mae, greater_is_better=False), n_jobs=1)
        search.fit(train[columns], train.cnt)
        # No future weather, no target components. Frozen estimator; only history advances.
        predictions[key] = np.maximum(search.predict(test[columns]), 0)
        fold_scores = [-float(search.cv_results_[f"split{i}_test_score"][search.best_index_]) for i in range(5)]
        results.append({"name": name, "metrics": regression_metrics(test.cnt, predictions[key]),
                        "cvMAE": float(-search.best_score_), "cvFoldMAE": fold_scores,
                        "params": search.best_params_, "predictionKey": key,
                        "note": "Training-only expanding-window MAE tuning; estimator frozen on holdout; negative predictions clipped at zero."})
    chosen = min(results, key=lambda model: model["cvMAE"])
    predictions["predicted"] = predictions[chosen["predictionKey"]]
    evidence = {"raw_daily_period": "2011-01-01 to 2012-12-31", "feature_warmup_rows": 28,
                "usable": date_range_info(frame), "train": date_range_info(train), "holdout": date_range_info(test),
                "folds": folds, "selection_metric": "mean expanding-window validation MAE (five folds), including baseline",
                "selected_model": chosen["name"], "selected_prediction_key": chosen["predictionKey"],
                "features": columns, "feature_count": len(columns), "horizon": "rolling one-step-ahead (next day)",
                "refit_during_holdout": False, "holdout_history": "Earlier holdout actuals are available after each day finishes; never future actuals.",
                "excluded_predictors": ["cnt", "casual", "registered", "temp", "atemp", "hum", "windspeed", "weathersit"]}
    return results, predictions, evidence


def records(frame: pd.DataFrame) -> list[dict]:
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def eda(day: pd.DataFrame, hour: pd.DataFrame) -> tuple[list[dict], dict]:
    monthly = day.assign(month=day.dteday.dt.strftime("%Y-%m")).groupby("month").agg(rentals=("cnt", "sum"), mean_daily=("cnt", "mean"), days=("cnt", "size")).reset_index()
    hourly = hour.groupby(["hr", "workingday"]).cnt.mean().unstack().reset_index().rename(columns={"hr": "hour", 0: "Non-working day", 1: "Working day"})
    seasons = day.groupby("season").cnt.agg(["mean", "size"]).reset_index().rename(columns={"mean": "mean_daily", "size": "days"})
    seasons["season"] = seasons.season.map(SEASONS)
    weather = day.groupby("weathersit").cnt.agg(["mean", "size"]).reset_index().rename(columns={"mean": "mean_daily", "size": "days"})
    weather["weather"] = weather.weathersit.map(WEATHER)
    weekdays = day.assign(weekday=day.dteday.dt.dayofweek).groupby("weekday").cnt.mean().reset_index(name="mean_daily")
    weekdays["day"] = weekdays.weekday.map(dict(enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])))
    working = day.groupby("workingday").cnt.agg(["mean", "size"]).reset_index().rename(columns={"mean": "mean_daily", "size": "days"})
    working["segment"] = working.workingday.map({0: "Non-working day", 1: "Working day"})
    correlations = day[["cnt", "temp", "atemp", "hum", "windspeed", "workingday"]].corr()
    corr = correlations["cnt"].drop("cnt").rename_axis("feature").reset_index(name="correlation")
    charts = [
        {"id": "monthly-demand", "title": "Daily demand across two years", "type": "line", "xKey": "month", "yKey": "mean_daily", "data": records(monthly), "note": "Monthly mean daily rentals; totals and sample sizes also retained."},
        {"id": "hourly-workingday", "title": "Commute peaks versus leisure demand", "type": "line", "xKey": "hour", "yKey": "Working day", "series": ["Working day", "Non-working day"], "data": records(hourly), "note": "Mean rentals per observed hour. Missing hour slots are not zero-filled."},
        {"id": "season-demand", "title": "Demand by dataset season", "type": "bar", "xKey": "season", "yKey": "mean_daily", "data": records(seasons), "note": "Codes follow current UCI metadata and calendar boundaries: 1 winter, 2 spring, 3 summer, 4 autumn. Archive Readme labels disagree; descriptive, not causal."},
        {"id": "weather-demand", "title": "Observed weather and same-day demand", "type": "bar", "xKey": "weather", "yKey": "mean_daily", "data": records(weather), "note": "EDA only. Weather is observed on the target day and excluded from forecasts. No daily category 4 observations."},
        {"id": "weekday-demand", "title": "Mean daily rentals by weekday", "type": "bar", "xKey": "day", "yKey": "mean_daily", "data": records(weekdays)},
        {"id": "workingday-demand", "title": "Working-day daily totals", "type": "bar", "xKey": "segment", "yKey": "mean_daily", "data": records(working)},
        {"id": "correlations", "title": "Same-day Pearson correlations with demand", "type": "bar", "xKey": "feature", "yKey": "correlation", "data": records(corr), "note": "Full-period descriptive associations, not predictive importances or causal estimates."}]
    summary = {"total_rentals": int(day.cnt.sum()), "mean_daily_rentals": float(day.cnt.mean()),
               "peak_date": str(day.loc[day.cnt.idxmax(), "dteday"].date()), "peak_daily_rentals": int(day.cnt.max()),
               "hourly_workingday_peak_hour": int(hourly.loc[hourly["Working day"].idxmax(), "hour"]),
               "hourly_nonworking_peak_hour": int(hourly.loc[hourly["Non-working day"].idxmax(), "hour"]),
               "correlation_matrix": json.loads(correlations.to_json()), "monthly": records(monthly),
               "seasons": records(seasons), "weather": records(weather), "workingday": records(working), "weekday": records(weekdays)}
    return charts, summary


def run(refresh: bool = False, output: Path | None = None, mirror: bool = False) -> dict:
    raw_day, raw_hour, provenance = download_data(refresh, mirror)
    day, hour, quality = clean_data(raw_day, raw_hour)
    frame, columns = build_features(day)
    models, predictions, evidence = fit_models(frame, columns)
    charts, summary = eda(day, hour)
    selected = next(model for model in models if model["name"] == evidence["selected_model"])
    baseline = models[0]
    improvement = 100 * (1 - selected["metrics"]["MAE"] / baseline["metrics"]["MAE"])
    charts.append({"id": "forecast-holdout", "title": "Rolling next-day forecast · untouched holdout", "type": "line", "xKey": "date", "yKey": "actual", "series": ["actual", "predicted", "seasonal_naive"], "data": records(predictions[["date", "actual", "predicted", "seasonal_naive"]]), "note": f"{evidence['selected_model']} selected by training CV. Earlier holdout demand enters lags after observation. Not a multi-step forecast."})
    charts.append({"id": "model-mae", "title": "Holdout MAE by model", "type": "bar", "xKey": "model", "yKey": "MAE", "data": [{"model": m["name"], "MAE": m["metrics"]["MAE"]} for m in models], "note": "Lower is better. Model choice is based on training CV, not this chart."})
    limitations = ["Historical Capital Bikeshare data from Washington, D.C., 2011–2012; educational demonstration, not a deployed city demand service.",
                   "Rolling one-step-ahead only: all previous days are observed, including earlier holdout days. Not a 141-day forecast made at a single origin.",
                   "Forecast assumes the previous day's finalized total is available at the forecast cutoff. Late reporting would require additional lag.",
                   "No weather forecasts are provided. Same-day observed weather is excluded from prediction, so storms and unexpected events can cause large errors.",
                   "Demand growth and only two years limit generalization; associations between weather, season and demand are confounded and not causal.",
                   "Missing hourly slots are left missing, not inferred as zero; hourly profiles are conditional on recorded slots.",
                   "Season names follow current UCI metadata and calendar dates, not the archive Readme's inconsistent names. Sample sizes differ; daily weather category 4 is absent."]
    result = {"slug": "mobility", "title": "Urban mobility demand", "subtitle": "When a city rides — and what yesterday can tell us about tomorrow",
              "source": {"name": "UCI Bike Sharing · Capital Bikeshare", "url": SOURCE_PAGE, "license": "CC BY 4.0", "note": "Fanaee-T, H. (2013), Bike Sharing, UCI Machine Learning Repository. DOI: 10.24432/C5W894. Daily and hourly records, 2011–2012. Download provenance: " + provenance["download_method"]},
              "generatedAt": datetime.now(timezone.utc).isoformat(),
              "overview": {"rows": len(raw_hour), "cleanRows": len(hour), "features": len(columns), "period": "2011-01-01 to 2012-12-31", "dailyRows": len(day)},
              "kpis": [{"label": "Recorded rentals", "value": summary["total_rentals"], "unit": "rides", "detail": "731 daily totals across 2011–2012"},
                       {"label": "Next-day forecast MAE", "value": round(selected["metrics"]["MAE"], 2), "unit": "rides/day", "detail": f"{selected['name']}; {evidence['holdout']['rows']} holdout days"},
                       {"label": "MAE vs weekly naive", "value": round(improvement, 2), "unit": "% reduction", "detail": "Holdout comparison; not a causal business impact"},
                       {"label": "Working-day peak", "value": summary["hourly_workingday_peak_hour"], "unit": ":00", "detail": "Mean rentals per observed hour"}],
              "quality": [{"label": key.replace("_", " "), "value": value} for key, value in quality.items()],
              "insights": [{"title": "Different rhythms, similar daily totals", "body": f"Working-day hourly demand peaks at {summary['hourly_workingday_peak_hour']}:00; non-working demand peaks at {summary['hourly_nonworking_peak_hour']}:00. Time-of-day planning matters beyond daily volume."},
                           {"title": "History helps, but shocks remain", "body": f"Training CV selects {selected['name']}. Its holdout MAE is {selected['metrics']['MAE']:.1f} rides/day versus {baseline['metrics']['MAE']:.1f} for weekly naive ({improvement:.1f}% reduction)."},
                           {"title": "Weather is association, not foresight", "body": "Same-day weather profiles and Pearson correlations describe the data only. Using observed target-day weather in a day-ahead forecast would overstate what an operator knew."}],
              "charts": charts, "models": models,
              "methodology": ["Fetch UCI data using the recorded official archive or explicitly requested commit-pinned CSV mirror; record SHA-256 fingerprints and validate keys, counts, date continuity and daily/hourly reconciliation before analysis.",
                              "Use target-date rows with demand lags 1/2/7/14/28 and rolling means 7/14/28 plus standard deviation 7, all shifted one day; add known calendar features.",
                              f"Drop 28 warm-up days. Train {evidence['train']['start']}–{evidence['train']['end']} ({evidence['train']['rows']} rows); holdout {evidence['holdout']['start']}–{evidence['holdout']['end']} ({evidence['holdout']['rows']} rows).",
                              "Compare weekly naive, scaled Ridge and gradient-boosted trees. Tune with five expanding TimeSeriesSplit folds on training only; include baseline when selecting by CV MAE.",
                              "Freeze the fitted estimator on holdout; advance observed demand history daily. Evaluate MAE, RMSE and R² on all holdout days. Negative learned predictions clipped at zero."],
              "limitations": limitations, "evidence": evidence, "provenance": provenance}
    out = ROOT / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(out / "predictions.csv", index=False)
    write_json(out / "eda.json", summary)
    write_json(out / "evaluation.json", {"models": models, "evidence": evidence, "quality": quality, "provenance": provenance,
                                         "environment": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__, "sklearn": sklearn.__version__}})
    write_json(output or ROOT.parents[1] / "public" / "data" / "mobility.json", result)
    print(json.dumps({"selected_model": evidence["selected_model"], "train": evidence["train"], "holdout": evidence["holdout"], "models": models, "quality": quality}, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download official archive again")
    parser.add_argument("--output", type=Path, help="Override dashboard JSON output path")
    parser.add_argument("--mirror", action="store_true", help="Explicitly use commit-pinned UCI CSV mirror when downloading; provenance records fallback")
    args = parser.parse_args()
    run(refresh=args.refresh, output=args.output, mirror=args.mirror)
