"""Exercise download, quality gates and full export using isolated test data."""
import io
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from projects.mobility import pipeline


@pytest.fixture
def source_frames():
    # Synthetic records are confined to tests and never used for delivered evidence.
    dates = pd.date_range("2011-01-01", periods=130)
    day = pd.DataFrame({"dteday": dates, "cnt": np.arange(130) * 24 + 240,
                        "casual": 0, "registered": np.arange(130) * 24 + 240,
                        "holiday": 0, "workingday": (dates.dayofweek < 5).astype(int),
                        "season": (np.arange(130) % 4) + 1, "weathersit": (np.arange(130) % 3) + 1,
                        "temp": np.linspace(.1, .9, 130), "atemp": np.linspace(.15, .85, 130),
                        "hum": .5, "windspeed": .2})
    hour = day.loc[day.index.repeat(24)].reset_index(drop=True)
    hour["hr"] = np.tile(np.arange(24), len(day))
    hour["cnt"] //= 24
    hour["registered"] //= 24
    return day, hour


def test_cleaning_reconciles_and_reports_missing_slots(source_frames):
    day, hour = source_frames
    _, _, quality = pipeline.clean_data(day, hour)
    assert quality["missing_hour_slots"] == 0
    assert quality["daily_hourly_total_mismatches"] == 0
    assert quality["rows_removed"] == quality["cells_imputed"] == 0


@pytest.mark.parametrize("column,value", [("cnt", -1), ("temp", 2), ("dteday", "not-a-date")])
def test_cleaning_rejects_invalid_source(source_frames, column, value):
    day, hour = source_frames
    day[column] = day[column].astype(object)
    day.loc[0, column] = value
    with pytest.raises(ValueError, match="validation"):
        pipeline.clean_data(day, hour)


def test_cleaning_rejects_missing_daily_dates(source_frames):
    day, hour = source_frames
    with pytest.raises(ValueError, match="gaps"):
        pipeline.clean_data(day.drop(10), hour)


def test_features_reject_duplicate_dates(source_frames):
    day, _ = source_frames
    with pytest.raises(ValueError, match="chronological"):
        pipeline.build_features(pd.concat([day, day.iloc[[-1]]]))


def test_split_rejects_too_few_days(source_frames):
    day, _ = source_frames
    with pytest.raises(ValueError, match="few"):
        pipeline.chronological_split(day.head(3))


def test_clipped_mae_matches_deployment_rule():
    assert pipeline.clipped_mae([0, 1], [-5, 2]) == .5


def test_full_export_is_finite_aggregate_and_training_selected(source_frames, tmp_path, monkeypatch):
    day, hour = source_frames
    monkeypatch.setattr(pipeline, "ROOT", tmp_path)
    monkeypatch.setattr(pipeline, "download_data", lambda *a: (day, hour, {"download_method": "isolated test fixture"}))
    output = tmp_path / "dashboard.json"
    result = pipeline.run(output=output)
    persisted = json.loads(output.read_text(encoding="utf-8"))
    assert persisted["slug"] == "mobility"
    assert len(result["models"]) == 3
    best = min(result["models"], key=lambda m: m["cvMAE"])
    assert result["evidence"]["selected_model"] == best["name"]
    holdout = result["evidence"]["holdout"]
    for fold in result["evidence"]["folds"]:
        assert fold["train"]["end"] < fold["validation"]["start"]
        assert fold["validation"]["end"] < holdout["start"]
    predictions = pd.read_csv(tmp_path / "outputs" / "predictions.csv")
    for model in result["models"]:
        expected = pipeline.regression_metrics(predictions.actual, predictions[model["predictionKey"]])
        for key, value in expected.items():
            assert model["metrics"][key] == pytest.approx(value)
    assert len(predictions) == holdout["rows"]
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("mirror", [False, True])
def test_download_records_hashes_caches_and_validates_archive(source_frames, tmp_path, monkeypatch, mirror):
    day, hour = source_frames
    files = {"day.csv": day.to_csv(index=False).encode(), "hour.csv": hour.to_csv(index=False).encode(),
             "Readme.txt": b"test fixture"}
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        for name, content in files.items():
            zipped.writestr(name, content)
    class Response:
        def __init__(self, content):
            self.content = content

        def raise_for_status(self):
            pass
    calls = []
    def get(url, **kwargs):
        calls.append(url)
        return Response(files[url.rsplit("/", 1)[-1]] if mirror else archive.getvalue())
    monkeypatch.setattr(pipeline, "ROOT", tmp_path)
    monkeypatch.setattr(pipeline.requests, "get", get)
    loaded_day, loaded_hour, provenance = pipeline.download_data(mirror=mirror)
    assert len(loaded_day) == len(day)
    assert len(loaded_hour) == len(hour)
    assert len(provenance["day_csv_sha256"]) == 64
    assert len(provenance["hour_csv_sha256"]) == 64
    assert len(calls) == (3 if mirror else 1)
    pipeline.download_data()
    assert len(calls) == (3 if mirror else 1)
