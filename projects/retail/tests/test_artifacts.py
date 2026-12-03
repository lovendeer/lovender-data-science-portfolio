"""Validate retained real-data deliverables after the full pipeline has run.

This test is skipped on a fresh checkout before outputs are generated; all other
tests remain offline and runnable without the original workbook.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

PROJECT = Path(__file__).resolve().parents[1]
FINDINGS = PROJECT / "outputs" / "findings.json"


@pytest.mark.skipif(not FINDINGS.exists(), reason="Run pipeline.py to generate real-data artifacts")
def test_real_dataset_artifacts_reconcile():
    report = json.loads(FINDINGS.read_text(encoding="utf-8"))
    assert report["overview"]["rows"] == 541909
    audit = report["audit"]
    assert sum(audit["partition"].values()) == 541909
    assert audit["purchase_rows"] == report["overview"]["cleanRows"]
    assert audit["gross_purchase_revenue"] - audit["return_adjustment_value"] == pytest.approx(audit["net_ledger_revenue"])
    monthly = pd.read_csv(PROJECT / "outputs" / "monthly.csv")
    countries = pd.read_csv(PROJECT / "outputs" / "countries.csv")
    baskets = pd.read_csv(PROJECT / "outputs" / "basket_distribution.csv")
    profiles = pd.read_csv(PROJECT / "outputs" / "cluster_profiles.csv")
    assert monthly.grossRevenue.sum() == pytest.approx(audit["gross_purchase_revenue"])
    assert monthly.netRevenue.sum() == pytest.approx(audit["net_ledger_revenue"])
    assert countries.revenue.sum() == pytest.approx(audit["gross_purchase_revenue"])
    assert baskets.orders.sum() == audit["purchase_invoices"]
    assert profiles.customers.sum() == audit["identified_customers"]
    assert profiles.revenueShare.sum() == pytest.approx(1)
    for row in report["cohorts"]["data"]:
        assert row["retention"][0] == 1
        assert all(value is None or 0 <= value <= 1 for value in row["retention"])
    # This throws on nonstandard NaN/Infinity, including nested chart extensions.
    json.dumps(report, allow_nan=False)
