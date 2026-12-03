"""Network-independent contract, privacy, cache and CLI regression tests."""
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from projects.retail import pipeline


@pytest.fixture
def sample():
    rows = []
    for customer in range(40):
        for order in range(1 + customer % 7):
            rows.append([f"{customer}-{order}", "A", "Gift", 1 + customer % 11,
                         pd.Timestamp("2011-01-01") + pd.Timedelta(days=customer * 3 + order),
                         1.5 + customer, 1000 + customer, "United Kingdom"])
    return pd.DataFrame(rows, columns=pipeline.REQUIRED)


def test_full_report_finite_common_contract_reconciles_and_contains_no_customer_records(sample, tmp_path):
    report, tables = pipeline.make_report(sample, {"archiveSha256": "test"})
    required = {"slug", "title", "subtitle", "source", "generatedAt", "overview", "kpis",
                "quality", "insights", "charts", "models", "methodology", "limitations"}
    assert required <= report.keys()
    serialized = json.dumps(report, allow_nan=False)
    assert '"CustomerID"' not in serialized
    assert report["overview"]["rows"] == len(sample)
    assert report["audit"]["gross_purchase_revenue"] == pytest.approx(tables["monthly"].grossRevenue.sum())
    assert len(tables["cluster_selection"]) == 5
    best = tables["cluster_selection"].sort_values("silhouette").iloc[-1]
    assert report["models"][0]["metrics"]["selectedK"] == best.k
    assert -1 <= best.silhouette <= 1
    assert sum(row["customers"] for row in report["clusterProfiles"]) == 40
    assert sum(report["audit"]["partition"].values()) == len(sample)
    assert tables["basket_distribution"].orders.sum() == sample.InvoiceNo.nunique()
    dashboard = tmp_path / "public" / "retail.json"
    output = tmp_path / "outputs"
    pipeline.save_report(report, tables, output, dashboard)
    assert json.loads(dashboard.read_text(encoding="utf-8")) == report
    assert (output / "findings.md").exists()
    assert len(pd.read_csv(output / "cohort_retention.csv")) == len(report["cohorts"]["data"])


def test_clustering_is_deterministic_and_uses_gross_purchase_values(sample):
    sales, _, _ = pipeline.clean_transactions(sample)
    rfm, _ = pipeline.build_rfm(sales)
    first, scores, _ = pipeline.fit_clusters(rfm)
    second, repeated, _ = pipeline.fit_clusters(rfm)
    pd.testing.assert_series_equal(first.Cluster, second.Cluster)
    assert scores == repeated


@pytest.mark.parametrize("column,value,expected", [
    ("UnitPrice", float("inf"), "invalid_numeric_or_keys"),
    ("Quantity", float("nan"), "invalid_numeric_or_keys"),
    ("InvoiceNo", None, "invalid_numeric_or_keys"),
    ("StockCode", "", "invalid_numeric_or_keys"),
    ("UnitPrice", -2, "nonpositive_prices"),
    ("InvoiceDate", None, "invalid_dates"),
])
def test_quarantine_invalid_rows(sample, column, value, expected):
    small = sample.head(1).astype(object)
    small.loc[0, column] = value
    sales, returns, audit = pipeline.clean_transactions(small)
    assert sales.empty and returns.empty
    assert audit[expected] == 1


def test_missing_description_is_not_discarded_and_empty_customer_is_unidentified(sample):
    small = sample.head(1).astype(object)
    small.loc[0, "Description"] = None
    small.loc[0, "CustomerID"] = " "
    sales, _, audit = pipeline.clean_transactions(small)
    assert len(sales) == 1
    assert audit["raw_missing_description_rows"] == 1
    assert audit["purchase_missing_customer_rows"] == 1


def test_empty_sales_rfm_rejected():
    with pytest.raises(ValueError, match="No valid purchases"):
        pipeline.build_rfm(pd.DataFrame())


def test_anonymous_only_population_has_no_customer_cohorts(sample):
    sample["CustomerID"] = None
    sales, _, _ = pipeline.clean_transactions(sample)
    with pytest.raises(ValueError, match="No identified purchase customers"):
        pipeline.build_rfm(sales)
    assert pipeline.cohort_retention(sales) == []


def test_return_only_month_is_preserved(sample):
    raw = sample.head(1).copy()
    return_row = raw.copy()
    return_row["InvoiceNo"] = "C999"
    return_row["Quantity"] = -2
    return_row["InvoiceDate"] = pd.Timestamp("2012-01-01")
    sales, returns, _ = pipeline.clean_transactions(pd.concat([raw, return_row]))
    monthly = pipeline.monthly_summary(sales, returns).set_index("month")
    assert monthly.loc["2012-01", "orders"] == 0
    assert monthly.loc["2012-01", "netRevenue"] == -3


def zip_bytes(member="Online Retail.xlsx"):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as bundle:
        bundle.writestr(member, b"workbook-test-content")
    return buffer.getvalue()


def test_cache_hash_validation_and_workbook_extraction(tmp_path):
    (tmp_path / "online-retail.zip").write_bytes(zip_bytes())
    workbook, provenance = pipeline.download_dataset(tmp_path)
    assert workbook.read_bytes() == b"workbook-test-content"
    assert len(provenance["archiveSha256"]) == 64
    assert json.loads((tmp_path / "provenance.json").read_text()) == provenance


def test_archive_without_workbook_rejected(tmp_path):
    (tmp_path / "online-retail.zip").write_bytes(zip_bytes("readme.txt"))
    with pytest.raises(ValueError, match="exactly one XLSX"):
        pipeline.download_dataset(tmp_path)


def test_corrupt_cached_archive_is_not_silently_used(tmp_path):
    payload = bytearray(zip_bytes())
    content_start = payload.index(b"workbook-test-content")
    payload[content_start] = ord("X")
    (tmp_path / "online-retail.zip").write_bytes(payload)
    with pytest.raises(ValueError, match="CRC check"):
        pipeline.download_dataset(tmp_path)


def test_download_uses_status_validation_and_atomic_cache(monkeypatch, tmp_path):
    class Response:
        content = zip_bytes()

        def raise_for_status(self):
            return None

    class Session:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def mount(self, *args):
            pass

        def get(self, url, timeout):
            assert url == pipeline.URL
            assert timeout == (30, 180)
            return Response()

    monkeypatch.setattr(pipeline.requests, "Session", Session)
    workbook, _ = pipeline.download_dataset(tmp_path)
    assert workbook.exists()
    assert not (tmp_path / "online-retail.download").exists()


def test_main_rejects_changed_source_row_count(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["pipeline.py", "--cache", str(tmp_path)])
    monkeypatch.setattr(pipeline, "download_dataset", lambda *args, **kwargs: (tmp_path / "test.xlsx", {}))
    monkeypatch.setattr(pd, "read_excel", lambda *args, **kwargs: pd.DataFrame({"x": [1]}))
    with pytest.raises(ValueError, match="expected 541,909"):
        pipeline.main()
