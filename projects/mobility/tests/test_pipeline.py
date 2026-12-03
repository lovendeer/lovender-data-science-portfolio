"""Leakage and evaluation contracts; these tests do not require a download."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from projects.mobility.pipeline import build_features, chronological_split, regression_metrics


@pytest.fixture
def daily():
    dates = pd.date_range("2011-01-01", periods=100)
    return pd.DataFrame({"dteday": dates, "cnt": np.arange(100) + 100,
                         "holiday": 0, "workingday": (dates.dayofweek < 5).astype(int),
                         "temp": 0.5, "casual": 20, "registered": 80})


def test_lags_and_rolling_windows_end_yesterday(daily):
    frame, columns = build_features(daily)
    row = frame.iloc[0]
    assert row["dteday"] == daily.iloc[28]["dteday"]
    assert row["lag_1"] == 127
    assert row["lag_7"] == 121
    assert row["lag_28"] == 100
    assert row["rolling_mean_7"] == np.mean(np.arange(121, 128))
    assert row["rolling_mean_28"] == np.mean(np.arange(100, 128))
    assert not {"cnt", "casual", "registered", "temp", "atemp", "hum", "windspeed", "weathersit"} & set(columns)


def test_current_and_future_counts_cannot_change_prediction_features(daily):
    frame, columns = build_features(daily)
    changed = daily.copy()
    changed.loc[50:, "cnt"] = 999999
    altered, _ = build_features(changed)
    pd.testing.assert_series_equal(frame.loc[frame.dteday == daily.iloc[50].dteday, columns].iloc[0],
                                   altered.loc[altered.dteday == daily.iloc[50].dteday, columns].iloc[0])


def test_split_is_ordered_and_exactly_80_percent(daily):
    frame, _ = build_features(daily)
    train, test = chronological_split(frame)
    assert len(train) == int(len(frame) * 0.8)
    assert train.dteday.max() < test.dteday.min()
    assert set(train.dteday).isdisjoint(test.dteday)


def test_split_rejects_unsorted_dates(daily):
    with pytest.raises(ValueError, match="chronological"):
        chronological_split(daily.iloc[::-1])


def test_metrics_use_actual_rmse_and_r2():
    result = regression_metrics([1, 2, 3], [1, 2, 4])
    assert result["MAE"] == pytest.approx(1 / 3)
    assert result["RMSE"] == pytest.approx(np.sqrt(1 / 3))
    assert result["R2"] == pytest.approx(0.5)


def test_metrics_reject_nonfinite_inputs():
    with pytest.raises(ValueError):
        regression_metrics([1, np.nan], [1, 2])
