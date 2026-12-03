"""Reproducible IBM sample churn analysis; exports aggregates, never row predictions.

The public CSV is IBM's fictional/synthetic telco sample, not operator observations.
All modeling and threshold decisions are fixed before final held-out evaluation.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import urllib.request

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, auc, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent
SOURCE_URL = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
SOURCE_SHA256 = "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91"
DEFAULT_CACHE = Path(os.environ.get("CHURN_CACHE", str(
    Path(os.environ["LOCALAPPDATA"]) / "Temp" / "opencode" / "churn"
    if "LOCALAPPDATA" in os.environ else ROOT / ".cache" / "churn")))
SEED = 42
NUMERIC = ["tenure", "MonthlyCharges", "TotalCharges"]
CATEGORIES = {
    "gender": {"Female", "Male"}, "SeniorCitizen": {"0", "1"},
    "Partner": {"Yes", "No"}, "Dependents": {"Yes", "No"},
    "PhoneService": {"Yes", "No"}, "MultipleLines": {"Yes", "No", "No phone service"},
    "InternetService": {"DSL", "Fiber optic", "No"},
    **{name: {"Yes", "No", "No internet service"} for name in
       ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]},
    "Contract": {"Month-to-month", "One year", "Two year"},
    "PaperlessBilling": {"Yes", "No"},
    "PaymentMethod": {"Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"},
    "Churn": {"Yes", "No"},
}
SOURCE = {
    "name": "IBM Telco Customer Churn — public fictional sample",
    "url": SOURCE_URL,
    "license": "IBM repository: Apache-2.0; no separate CSV-specific license statement found",
    "note": "Publicly downloadable synthetic/fictional sample customers, not real operator observations. IBM documentation describes a fictional telco. Repository README licenses the code pattern under Apache-2.0; do not reinterpret that as an independently verified dataset-specific grant.",
    "licenseUrl": "https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/LICENSE",
    "readmeUrl": "https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/README.md#license",
    "provenanceUrl": "https://www.ibm.com/docs/en/cognos-analytics/11.2.0?topic=samples-telco-customer-churn",
    "sha256": SOURCE_SHA256,
}


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def fetch_data(cache: Path = DEFAULT_CACHE) -> Path:
    """Download once; verify a pinned digest on *every* use, including cache hits."""
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / "Telco-Customer-Churn.csv"
    payload = path.read_bytes() if path.exists() else urllib.request.urlopen(SOURCE_URL, timeout=60).read()
    actual = hashlib.sha256(payload).hexdigest()
    if actual != SOURCE_SHA256:
        raise ValueError(f"SHA-256 mismatch: expected {SOURCE_SHA256}, got {actual}; inspect upstream changes, never silently repin")
    if not path.exists():
        path.write_bytes(payload)
    return path


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    expected = set(CATEGORIES) | set(NUMERIC) | {"customerID"}
    if set(raw.columns) != expected:
        raise ValueError("Unexpected input schema")
    frame = raw.copy()
    for column in frame.select_dtypes(include=["object", "string"]).columns:
        frame[column] = frame[column].astype("string").str.strip()
    report = {"rawRows": len(frame), "exactDuplicatesRemoved": int(frame.duplicated().sum())}
    frame = frame.drop_duplicates().reset_index(drop=True)
    if frame.customerID.isna().any() or frame.customerID.eq("").any() or frame.customerID.duplicated().any():
        raise ValueError("Missing or conflicting duplicate customerID; cannot split independently")
    for column, allowed in CATEGORIES.items():
        if frame[column].isna().any() or not set(frame[column].astype(str)).issubset(allowed):
            raise ValueError(f"Unexpected category in {column}")
        frame[column] = frame[column].astype(str)
    blank = frame.TotalCharges.isna() | frame.TotalCharges.astype("string").str.strip().eq("")
    report["totalChargesBlanks"] = int(blank.sum())
    for column in NUMERIC:
        original = frame[column]
        values = pd.to_numeric(original.mask(blank) if column == "TotalCharges" else original, errors="coerce")
        missing_allowed = blank if column == "TotalCharges" else pd.Series(False, index=frame.index)
        if (values.isna() & ~missing_allowed).any() or np.isinf(values.fillna(0)).any() or (values.dropna() < 0).any():
            raise ValueError(f"Invalid numeric values in {column}")
        frame[column] = values.astype(float)
    if (frame.tenure > 72).any() or (frame.tenure % 1 != 0).any():
        raise ValueError("tenure outside sample's integer 0–72 month range")
    report["blankTotalChargesAtZeroTenure"] = int((blank & frame.tenure.eq(0)).sum())
    internet_columns = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]
    inconsistent = frame.MultipleLines.eq("No phone service") != frame.PhoneService.eq("No")
    for column in internet_columns:
        inconsistent |= frame[column].eq("No internet service") != frame.InternetService.eq("No")
    if inconsistent.any():
        raise ValueError("Inconsistent service categories")
    report.update(cleanRows=len(frame), remainingDuplicateIds=0,
                  missingNumericCells=int(frame[NUMERIC].isna().sum().sum()),
                  categoryChecksPassed=len(CATEGORIES), inconsistentServiceRows=0,
                  identicalNonIdRows=int(frame.drop(columns="customerID").duplicated().sum()),
                  identicalFeatureRows=int(frame.drop(columns=["customerID", "Churn"]).duplicated().sum()))
    frame["Churn"] = frame.Churn.map({"No": 0, "Yes": 1}).astype(int)
    return frame, report


def make_splits(target: pd.Series) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    indices = np.arange(len(target))
    train, holdout = train_test_split(indices, test_size=.4, stratify=target, random_state=SEED)
    validation, test = train_test_split(holdout, test_size=.5, stratify=target.iloc[holdout], random_state=SEED)
    return train, validation, test


def make_preprocessor(features: pd.DataFrame) -> ColumnTransformer:
    numeric = [column for column in NUMERIC if column in features]
    categorical = [column for column in features if column not in numeric]
    return ColumnTransformer([
        ("numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
    ], remainder="drop")


def evaluate(target, probabilities, threshold: float) -> dict:
    """Positive class is Churn=Yes; AP is non-interpolated, PR AUC trapezoidal."""
    target, probabilities = np.asarray(target), np.asarray(probabilities)
    prediction = (probabilities >= threshold).astype(int)
    precision, recall, _ = precision_recall_curve(target, probabilities)
    return {
        "rocAuc": float(roc_auc_score(target, probabilities)),
        "averagePrecision": float(average_precision_score(target, probabilities)),
        "prAuc": float(auc(recall, precision)),
        "precision": float(precision_score(target, prediction, zero_division=0)),
        "recall": float(recall_score(target, prediction, zero_division=0)),
        "f1": float(f1_score(target, prediction, zero_division=0)),
        "accuracy": float(accuracy_score(target, prediction)),
        "brierScore": float(brier_score_loss(target, probabilities)),
        "positiveRate": float(np.mean(target)), "threshold": float(threshold),
        "confusionMatrix": confusion_matrix(target, prediction, labels=[0, 1]).tolist(),
    }


def select_threshold(validation_target, validation_probabilities) -> tuple[float, list[dict]]:
    """Maximize validation F1 on a predeclared .05–.95 grid; highest cutoff wins ties."""
    trace = [{"threshold": round(float(threshold), 3),
              "f1": float(f1_score(validation_target, np.asarray(validation_probabilities) >= threshold, zero_division=0))}
             for threshold in np.round(np.linspace(.05, .95, 181), 3)]
    best = max(trace, key=lambda row: (row["f1"], row["threshold"]))
    return best["threshold"], trace


def risk_buckets(target, probabilities) -> list[dict]:
    """Fixed, illustrative probability bands; observed rates are not calibration claims."""
    frame = pd.DataFrame({"target": np.asarray(target), "probability": np.asarray(probabilities)})
    frame["bucket"] = pd.cut(frame.probability, [-np.inf, .2, .5, np.inf], right=False,
                             labels=["Low (<20%)", "Medium (20–<50%)", "High (≥50%)"])
    return [{"bucket": str(label), "customers": len(group), "churned": int(group.target.sum()),
             "observedChurnPct": float(group.target.mean() * 100),
             "meanPredictedPct": float(group.probability.mean() * 100)}
            for label, group in frame.groupby("bucket", observed=True)]


def associations(frame: pd.DataFrame, column: str) -> list[dict]:
    return [{"segment": str(label), "customers": len(group), "churned": int(group.Churn.sum()),
             "churnPct": float(group.Churn.mean() * 100)}
            for label, group in frame.groupby(column, observed=True, sort=True)]


def chart(identifier, title, data, x_key, y_key, note, kind="bar") -> dict:
    return {"id": identifier, "title": title, "type": kind, "xKey": x_key, "yKey": y_key,
            "data": data, "note": note}


def run(output_dir: Path = ROOT / "outputs", dashboard_path: Path | None = None,
        cache: Path = DEFAULT_CACHE) -> dict:
    raw_path = fetch_data(cache)
    frame, quality = clean_data(pd.read_csv(raw_path, dtype=str, keep_default_na=False))
    features = frame.drop(columns=["customerID", "Churn"])
    target = frame.Churn
    train_idx, validation_idx, test_idx = make_splits(target)
    x_train, x_validation, x_test = [features.iloc[idx] for idx in (train_idx, validation_idx, test_idx)]
    y_train, y_validation, y_test = [target.iloc[idx] for idx in (train_idx, validation_idx, test_idx)]
    estimators = {
        "Dummy (training prevalence)": DummyClassifier(strategy="prior"),
        "Logistic regression": LogisticRegression(C=1., max_iter=2000, random_state=SEED),
        "Random forest": RandomForestClassifier(n_estimators=250, min_samples_leaf=5,
                                                max_features="sqrt", random_state=SEED, n_jobs=1),
    }
    fitted, validation = {}, {}
    for name, estimator in estimators.items():
        model = Pipeline([("preprocess", make_preprocessor(features)), ("model", estimator)])
        model.fit(x_train, y_train)
        probabilities = model.predict_proba(x_validation)[:, 1]
        validation[name] = evaluate(y_validation, probabilities, .5)
        fitted[name] = model
    selected = max(validation, key=lambda name: validation[name]["averagePrecision"])
    model = fitted[selected]
    val_probabilities = model.predict_proba(x_validation)[:, 1]
    threshold, threshold_trace = select_threshold(y_validation, val_probabilities)
    val_frozen = evaluate(y_validation, val_probabilities, threshold)
    # Diagnostics on validation only. No refit or test-driven model/threshold changes.
    permutation = permutation_importance(model, x_validation, y_validation, scoring="average_precision",
                                         n_repeats=5, random_state=SEED, n_jobs=1)
    importance = sorted([{"feature": column, "apDecrease": float(mean), "std": float(std)}
                         for column, mean, std in zip(features.columns, permutation.importances_mean,
                                                      permutation.importances_std)],
                        key=lambda row: row["apDecrease"], reverse=True)
    # Final test prediction occurs once; all later summaries reuse this fixed vector.
    test_probabilities = model.predict_proba(x_test)[:, 1]
    test_metrics = evaluate(y_test, test_probabilities, threshold)
    buckets = risk_buckets(y_test, test_probabilities)
    fairness = []
    for attribute in ["gender", "SeniorCitizen"]:
        for label in sorted(x_test[attribute].unique()):
            mask = x_test[attribute].eq(label).to_numpy()
            metrics = evaluate(y_test.iloc[np.flatnonzero(mask)], test_probabilities[mask], threshold)
            fairness.append({"attribute": attribute, "group": str(label), "rows": int(mask.sum()),
                             **{key: metrics[key] for key in ["precision", "recall", "f1", "positiveRate"]}})
    split_summary = [{"split": name, "rows": len(idx), "positiveRows": int(target.iloc[idx].sum()),
                      "churnPct": float(target.iloc[idx].mean() * 100),
                      "indexSha256": hashlib.sha256(np.asarray(idx, dtype="<i8").tobytes()).hexdigest()}
                     for name, idx in zip(["train", "validation", "test"], [train_idx, validation_idx, test_idx])]
    # Full-sample EDA is descriptive, generated only after model/threshold decisions are frozen.
    eda_frame = frame.copy()
    eda_frame["tenureBucket"] = pd.cut(eda_frame.tenure, [-1, 12, 24, 48, 72],
                                      labels=["00–12 months", "13–24 months", "25–48 months", "49–72 months"])
    eda = {name: associations(eda_frame, name) for name in
           ["tenureBucket", "Contract", "InternetService", "PaymentMethod"]}
    matrix = test_metrics["confusionMatrix"]
    cm_bars = [{"outcome": name, "customers": count} for name, count in
               zip(["True negative", "False positive", "False negative", "True positive"], np.asarray(matrix).ravel().tolist())]
    limitations = [
        "IBM fictional/synthetic sample customers; public source does not establish real operator observational provenance. Educational portfolio demonstration, not a client deployment.",
        "No snapshot dates or longitudinal history: random stratified holdout, not an out-of-time forecast. Service variables may be contemporaneous with last-month churn; operational timing must be audited before deployment.",
        "No causal identification or retention experiment. Contract, tenure and service associations do not prove reasons for churn or the effect of an intervention.",
        "One seeded split and a small fixed model comparison; no nested cross-validation, uncertainty intervals, external validation, drift monitoring or demonstrated business ROI.",
        "Distinct customer IDs can share identical coarse feature profiles; retained as different sample customers, not deduplicated as entities. This row-level split does not guarantee disjoint feature signatures or unseen-household generalization.",
        "F1 threshold ignores intervention cost, customer value and capacity. Probabilities are uncalibrated; fixed risk bands are descriptive, not production action rules.",
        "Gender and senior-citizen attributes are included in this teaching benchmark. Group metrics are exploratory, small-sample and not a fairness certification; assess legal basis, proxy effects, intersectional disparities and exclusion sensitivity before any operational use.",
        "IBM repository states Apache-2.0 for the code pattern; no independent CSV-specific license statement found. Reuse must preserve attribution and verify any applicable data rights.",
    ]
    methodology = [
        f"Download IBM CSV with timeout; reuse local cache only after SHA-256 verification ({SOURCE_SHA256}). Seed {SEED}; log exact runtime package versions and split index hashes.",
        "Validate exact schema, allowed categorical values, consistent phone/internet service markers, finite nonnegative numeric values and integer tenure 0–72. Strip whitespace, remove exact duplicate rows, fail on conflicting duplicate/missing IDs.",
        "Blank TotalCharges become missing, not zero. Retain all valid customers; fit median imputation and numeric standardization on training only. One-hot encoding learns training categories; unseen categories are ignored at transform time.",
        "Exclude customerID and target from 19 features. Stratified train/validation/test 60/20/20 by row, with disjoint indices. Fit preprocessing and models only on train, without resampling or class weighting.",
        "Compare training-prevalence dummy, logistic regression and fixed random forest by validation average precision (AP). AP baseline is the evaluation set's positive prevalence; accuracy alone is misleading under imbalance.",
        "Choose the winning model by validation AP, then maximize validation F1 on a prespecified 181-point threshold grid .05–.95; highest threshold wins ties. Do not refit or tune using test.",
        "Freeze model and threshold; produce one test probability vector. Report ROC AUC, non-interpolated AP, trapezoidal PR AUC, precision, recall, F1, accuracy, Brier score and confusion matrix. AP and trapezoidal PR AUC are not interchangeable.",
        "Compute raw-feature permutation importance only on validation (five repeats, AP decrease). Correlated predictors share signal; decreases can be negative and are not causal effects.",
        "Aggregate full-sample EDA after selection; fixed test risk bands compare mean score with observed churn. Dashboard EDA filters never retrain models or change held-out scores.",
    ]
    month = next(row for row in eda["Contract"] if row["segment"] == "Month-to-month")
    two_year = next(row for row in eda["Contract"] if row["segment"] == "Two year")
    overview = {"rows": len(raw_path.read_text().splitlines()) - 1, "cleanRows": len(frame),
                "features": features.shape[1], "period": "Undated sample; churn label refers to last month"}
    dashboard = {
        "slug": "churn", "title": "Customer churn, carefully evaluated",
        "subtitle": "IBM fictional telco sample · leakage-aware classification · validation-frozen decisions",
        "source": SOURCE, "generatedAt": datetime.now(timezone.utc).isoformat(), "overview": overview,
        "kpis": [
            {"label": "Sample customers", "value": len(frame), "detail": "Public IBM fictional/synthetic sample"},
            {"label": "Observed churn", "value": float(target.mean() * 100), "unit": "%", "detail": f"{int(target.sum()):,} positives; full sample"},
            {"label": "Test ROC AUC", "value": test_metrics["rocAuc"], "detail": "Frozen model; untouched 20% test partition"},
            {"label": "Test average precision", "value": test_metrics["averagePrecision"], "detail": f"Test prevalence baseline {y_test.mean():.3f}; non-interpolated AP"},
            {"label": "Test recall", "value": test_metrics["recall"] * 100, "unit": "%", "detail": f"Validation-selected threshold {threshold:.3f}"},
            {"label": "Test F1", "value": test_metrics["f1"], "detail": "No post-test threshold adjustment"},
        ],
        "quality": [{"label": key, "value": value} for key, value in quality.items()],
        "insights": [
            {"title": "Contracts are associated with churn, not proven causes",
             "body": f"Month-to-month churn is {month['churnPct']:.1f}% ({month['customers']:,} sample customers), versus {two_year['churnPct']:.1f}% on two-year contracts ({two_year['customers']:,}). Selection, tenure and service mix can confound this comparison."},
            {"title": "Ranking exceeds a prevalence baseline in this sample",
             "body": f"{selected} wins validation AP. Frozen test AP is {test_metrics['averagePrecision']:.3f} versus prevalence {y_test.mean():.3f}; test ROC AUC is {test_metrics['rocAuc']:.3f}. This is not evidence of production retention uplift."},
            {"title": "Classification trades false alarms against missed churn",
             "body": f"At threshold {threshold:.3f}, frozen test precision is {test_metrics['precision']:.1%}, recall {test_metrics['recall']:.1%}; {matrix[0][1]} false positives and {matrix[1][0]} false negatives. An operational cutoff needs explicit cost and capacity inputs."},
            {"title": "Missing bills are retained, not fabricated as zero",
             "body": f"{quality['totalChargesBlanks']} blank TotalCharges values, all {quality['blankTotalChargesAtZeroTenure']} at zero tenure, are imputed using the training-only median. Missing does not prove a zero bill."},
        ],
        "charts": [
            *[chart(name.lower(), title, eda[name], "segment", "churnPct", "Full-sample descriptive association; percentage churn; not causal. Filters change EDA only.")
              for name, title in [("tenureBucket", "Churn by tenure bucket"), ("Contract", "Churn by contract"),
                                  ("InternetService", "Churn by internet service"), ("PaymentMethod", "Churn by payment method")]],
            chart("confusion-matrix", "Frozen test classification outcomes", cm_bars, "outcome", "customers",
                  f"Test n={len(y_test)}; threshold {threshold:.3f}; rows in matrix are actual No/Yes, columns predicted No/Yes."),
            chart("risk-buckets", "Observed test churn by score band", buckets, "bucket", "observedChurnPct",
                  "Fixed score bands, not personalized advice. Observed rates are not guaranteed future risk."),
            chart("permutation-importance", "Validation permutation importance", importance[:10], "feature", "apDecrease",
                  "Mean validation AP decrease over five raw-column permutations; correlated features share importance."),
            chart("model-comparison", "Validation model comparison", [{"model": name, "averagePrecision": result["averagePrecision"]} for name, result in validation.items()],
                  "model", "averagePrecision", "Only validation scores select the model; no test-set model competition."),
        ],
        "models": [{"name": name, "metrics": {key: value for key, value in result.items() if key != "confusionMatrix"},
                    "note": "Validation metrics at threshold 0.5 (not final test scores)." + (" Selected by validation AP." if name == selected else "")}
                   for name, result in validation.items()] + [
                       {"name": f"{selected} — frozen test", "metrics": {key: value for key, value in test_metrics.items() if key != "confusionMatrix"},
                        "note": f"Only selected model evaluated on test; validation-only F1 threshold {threshold:.3f}."}],
        "methodology": methodology, "limitations": limitations,
        "evaluation": {"selectedModel": selected, "selectionMetric": "validation average precision",
                       "threshold": threshold, "thresholdObjective": "validation F1; highest-threshold tie-break",
                       "testRows": len(test_idx), "featureColumns": features.columns.tolist(),
                       "splitSummary": split_summary, "validationAtFrozenThreshold": val_frozen, "test": test_metrics,
                       "confusionMatrixLabels": {"rows": ["Actual No", "Actual Yes"], "columns": ["Predicted No", "Predicted Yes"]},
                       "fairnessExploratoryTest": fairness, "riskBuckets": buckets},
    }
    runtime = {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
               "scipy": scipy.__version__, "scikit-learn": sklearn.__version__}
    manifest = {"source": SOURCE, "bytes": raw_path.stat().st_size, "seed": SEED, "runtime": runtime,
                "cleaning": quality, "splits": split_summary,
                "hyperparameters": {"logistic": {"C": 1., "max_iter": 2000},
                                    "randomForest": {"n_estimators": 250, "min_samples_leaf": 5, "max_features": "sqrt"}},
                "selectedModel": selected, "threshold": threshold,
                "trainingTotalChargesMedian": float(model.named_steps["preprocess"].named_transformers_["numeric"].named_steps["impute"].statistics_[2])}
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "findings.json", dashboard)
    write_json(output_dir / "validation_thresholds.json", threshold_trace)
    write_json(output_dir / "validation_permutation_importance.json", importance)
    pd.DataFrame(cm_bars).to_csv(output_dir / "test_confusion_counts.csv", index=False)
    pd.DataFrame(buckets).to_csv(output_dir / "test_risk_buckets.csv", index=False)
    (output_dir / "findings.md").write_text(
        "# Measured churn findings\n\n" + "\n\n".join(f"## {row['title']}\n{row['body']}" for row in dashboard["insights"])
        + "\n\n## Limitations\n" + "\n".join("- " + item for item in limitations) + "\n", encoding="utf-8")
    if dashboard_path is not None:
        write_json(dashboard_path, dashboard)
    return dashboard


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    args = parser.parse_args()
    result = run(cache=args.cache, dashboard_path=ROOT.parents[1] / "public" / "data" / "churn.json")
    print(json.dumps({"rows": result["overview"], "model": result["evaluation"]["selectedModel"],
                      "test": result["evaluation"]["test"]}, indent=2))
