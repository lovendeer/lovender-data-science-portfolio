"""Regression tests for data integrity, leakage boundaries and frozen evaluation."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from projects.churn.pipeline import (CATEGORIES, SOURCE_SHA256, clean_data, evaluate, fetch_data,
                      make_preprocessor, make_splits, risk_buckets, run,
                      select_threshold)


@pytest.fixture
def frame():
    row = {column: sorted(values)[0] for column, values in CATEGORIES.items()}
    row.update(customerID="fixture-only", tenure="0", MonthlyCharges="20.0", PhoneService="Yes",
               TotalCharges=" ", Churn="No")
    return pd.DataFrame([row])


def test_blank_total_charges_retained_as_missing(frame):
    cleaned, report = clean_data(frame)
    assert pd.isna(cleaned.TotalCharges.iloc[0])
    assert report["totalChargesBlanks"] == 1
    assert report["blankTotalChargesAtZeroTenure"] == 1
    assert report["cleanRows"] == 1


def test_exact_duplicates_removed_but_conflicting_ids_rejected(frame):
    cleaned, report = clean_data(pd.concat([frame, frame], ignore_index=True))
    assert len(cleaned) == 1
    assert report["exactDuplicatesRemoved"] == 1
    other = frame.copy()
    other["tenure"] = "1"
    with pytest.raises(ValueError, match="customerID"):
        clean_data(pd.concat([frame, other], ignore_index=True))


@pytest.mark.parametrize("column,value", [("Contract", "bad"), ("Churn", "maybe"),
                                              ("SeniorCitizen", "3"), ("TotalCharges", "oops"),
                                              ("tenure", "-1"), ("MonthlyCharges", "inf")])
def test_invalid_fields_fail_closed(frame, column, value):
    frame[column] = value
    with pytest.raises(ValueError):
        clean_data(frame)


def test_missing_schema_rejected(frame):
    with pytest.raises(ValueError, match="schema"):
        clean_data(frame.drop(columns="Churn"))


def test_stratified_split_disjoint_exhaustive_and_repeatable():
    target = pd.Series([0] * 750 + [1] * 250)
    first = make_splits(target)
    second = make_splits(target)
    assert [len(part) for part in first] == [600, 200, 200]
    assert len(set.union(*(set(part) for part in first))) == 1000
    for i in range(3):
        assert np.array_equal(first[i], second[i])
        assert target.iloc[first[i]].mean() == .25
        for j in range(i):
            assert set(first[i]).isdisjoint(first[j])


def test_preprocessor_fits_train_only_and_tolerates_unseen_categories():
    train = pd.DataFrame({"tenure": [1, 3], "MonthlyCharges": [20., 40.],
                          "TotalCharges": [np.nan, 60.], "Contract": ["One year", "One year"]})
    pre = make_preprocessor(train)
    pre.fit(train)
    assert pre.named_transformers_["numeric"].named_steps["impute"].statistics_.tolist() == [2, 30, 60]
    future = train.copy()
    future["Contract"] = "never seen"
    future["TotalCharges"] = 10000
    assert np.isfinite(pre.transform(future)).all()
    assert pre.named_transformers_["numeric"].named_steps["impute"].statistics_[2] == 60


def test_threshold_uses_validation_f1_and_deterministic_highest_tie():
    threshold, trace = select_threshold([0, 0, 1, 1], [.1, .2, .4, .8])
    assert threshold == .4
    assert max(row["f1"] for row in trace) == 1
    metrics = evaluate([0, 0, 1, 1], [.1, .2, .4, .8], threshold)
    assert metrics["f1"] == 1
    assert metrics["confusionMatrix"] == [[2, 0], [0, 2]]


def test_known_metrics_and_ap_baseline():
    result = evaluate([0, 0, 1, 1], [.1, .8, .4, .9], .5)
    assert result["precision"] == .5
    assert result["recall"] == .5
    assert result["f1"] == .5
    assert result["rocAuc"] == .75
    assert result["averagePrecision"] == pytest.approx(5 / 6)
    assert result["positiveRate"] == .5
    assert result["confusionMatrix"] == [[1, 1], [1, 1]]


def test_risk_buckets_include_probability_boundaries():
    buckets = risk_buckets([0, 1, 0, 1], [0, .2, .5, 1])
    assert sum(row["customers"] for row in buckets) == 4
    assert [row["customers"] for row in buckets] == [1, 1, 2]
    assert buckets[-1]["observedChurnPct"] == 50


def test_aggregate_svg_charts_are_valid_xml_and_escape_labels():
    from xml.etree.ElementTree import fromstring
    from projects.churn.visuals import bar_svg, confusion_svg
    image = bar_svg([{"label": "A & B <20%", "value": 45.}], "label", "value", "Rate <50%")
    assert fromstring(image).attrib["aria-label"] == "Rate <50%"
    assert "A &amp; B &lt;20%" in image
    matrix = fromstring(confusion_svg([[910, 125], [175, 199]]))
    assert matrix.attrib["role"] == "img"
    assert "910" in ''.join(matrix.itertext())


def test_hash_cache_rejects_tampering(tmp_path):
    (tmp_path / "Telco-Customer-Churn.csv").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA-256"):
        fetch_data(tmp_path)


def test_download_checks_hash_then_reuses_cache_without_network(tmp_path, monkeypatch):
    import io
    from projects.churn import pipeline
    payload = b"tiny,fixture\n1,2\n"
    monkeypatch.setattr(pipeline, "SOURCE_SHA256", hashlib.sha256(payload).hexdigest())
    monkeypatch.setattr(pipeline.urllib.request, "urlopen", lambda *args, **kwargs: io.BytesIO(payload))
    path = fetch_data(tmp_path)
    assert path.read_bytes() == payload
    def network_forbidden(*args, **kwargs):
        pytest.fail("cache reuse must not contact the network")
    monkeypatch.setattr(pipeline.urllib.request, "urlopen", network_forbidden)
    assert fetch_data(tmp_path) == path


def test_invalid_service_combination_rejected(frame):
    frame["PhoneService"] = "No"
    with pytest.raises(ValueError, match="service categories"):
        clean_data(frame)


@pytest.mark.parametrize("value", ["73", "1.5"])
def test_invalid_tenure_range_or_fraction_rejected(frame, value):
    frame["tenure"] = value
    with pytest.raises(ValueError, match="tenure"):
        clean_data(frame)


@pytest.mark.integration
def test_full_pipeline_contract_and_no_identifiers(tmp_path):
    """Uses the real hash-verified cache; never requires network in the test itself."""
    from projects.churn.pipeline import DEFAULT_CACHE
    raw = DEFAULT_CACHE / "Telco-Customer-Churn.csv"
    if not raw.is_file():
        pytest.skip("Run the churn pipeline first to populate the real-data integration cache")
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == SOURCE_SHA256
    dashboard = run(output_dir=tmp_path, dashboard_path=tmp_path / "dashboard.json")
    expected = {"slug", "title", "subtitle", "source", "generatedAt", "overview", "kpis",
                "quality", "insights", "charts", "models", "methodology", "limitations"}
    assert expected <= dashboard.keys()
    assert dashboard["overview"]["rows"] == 7043
    assert dashboard["overview"]["cleanRows"] == 7043
    assert dashboard["overview"]["features"] == 19
    assert dashboard["evaluation"]["testRows"] == 1409
    assert "customerID" not in dashboard["evaluation"]["featureColumns"]
    assert sum(map(sum, dashboard["evaluation"]["test"]["confusionMatrix"])) == 1409
    text = json.dumps(dashboard, allow_nan=False)
    source_ids = set(pd.read_csv(raw, usecols=["customerID"])["customerID"].astype(str))
    import re
    assert source_ids.isdisjoint(re.findall(r"\b\d{4}-[A-Z]{5}\b", text))
    assert not any("prediction" in path.name.lower() for path in tmp_path.iterdir())
    assert all(len(chart["data"]) < 100 for chart in dashboard["charts"])
    assert json.loads((tmp_path / "dashboard.json").read_text())["slug"] == "churn"
    decision_trace = json.loads((tmp_path / "validation_thresholds.json").read_text())
    assert dashboard["evaluation"]["threshold"] == max(decision_trace, key=lambda row: (row["f1"], row["threshold"]))["threshold"]
    assert dashboard["evaluation"]["validationAtFrozenThreshold"]["f1"] == max(row["f1"] for row in decision_trace)
