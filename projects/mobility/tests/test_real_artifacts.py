"""Cross-check delivered aggregate evidence; no raw source or network required."""
import json
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1]))
from projects.mobility.pipeline import regression_metrics


@pytest.fixture(scope="module")
def evaluation():
    return json.loads((ROOT / "outputs" / "evaluation.json").read_text(encoding="utf-8"))


def test_real_holdout_metrics_are_reproducible_from_predictions(evaluation):
    prediction = pd.read_csv(ROOT / "outputs" / "predictions.csv")
    assert len(prediction) == 141
    assert prediction.date.min() == "2012-08-13"
    assert prediction.date.max() == "2012-12-31"
    for model in evaluation["models"]:
        actual = regression_metrics(prediction.actual, prediction[model["predictionKey"]])
        for metric in actual:
            assert actual[metric] == pytest.approx(model["metrics"][metric], rel=1e-10)
    # Later holdout weekly-naive forecasts really use earlier observed demand.
    assert (prediction.seasonal_naive.iloc[7:].to_numpy() == prediction.actual.iloc[:-7].to_numpy()).all()


def test_real_date_partitions_and_training_only_selection(evaluation):
    evidence = evaluation["evidence"]
    assert evidence["train"] == {"start": "2011-01-29", "end": "2012-08-12", "rows": 562}
    assert evidence["feature_warmup_rows"] + evidence["train"]["rows"] + evidence["holdout"]["rows"] == 731
    selected = min(evaluation["models"], key=lambda m: m["cvMAE"])
    assert selected["name"] == evidence["selected_model"] == "Ridge regression"
    for fold in evidence["folds"]:
        assert fold["train"]["end"] < fold["validation"]["start"]
        assert fold["validation"]["end"] < evidence["holdout"]["start"]


def test_real_quality_and_provenance_are_explicit(evaluation):
    quality = evaluation["quality"]
    assert quality["daily_clean_rows"] == 731
    assert quality["hourly_clean_rows"] == 17379
    assert quality["missing_hour_slots"] == 165
    assert quality["daily_hourly_total_mismatches"] == 0
    assert evaluation["provenance"]["day_csv_sha256"] == "a6bcf826782d3c0fbfdcbeead17cd0884185a0dafe8ff10cd48a874ee7ba18be"
    assert "mirror" in evaluation["provenance"]["download_method"].lower()


def test_dashboard_obeys_common_contract_and_matches_evidence(evaluation):
    path = ROOT.parents[1] / "public" / "data" / "mobility.json"
    dashboard = json.loads(path.read_text(encoding="utf-8"))
    required = {"slug", "title", "subtitle", "source", "generatedAt", "overview", "kpis", "quality", "insights", "charts", "models", "methodology", "limitations"}
    assert required <= dashboard.keys()
    assert dashboard["models"] == evaluation["models"]
    json.dumps(dashboard, allow_nan=False)
    for chart in dashboard["charts"]:
        assert chart["type"] in {"bar", "line", "scatter"}
        assert chart["data"]
        for row in chart["data"]:
            assert chart["xKey"] in row and chart["yKey"] in row
