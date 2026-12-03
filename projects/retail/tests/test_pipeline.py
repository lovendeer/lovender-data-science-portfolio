"""Small adversarial examples for financial accounting and customer aggregation."""
from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from projects.retail.pipeline import clean_transactions, build_rfm, monthly_summary, cohort_retention


def frame(rows):
    return pd.DataFrame(rows, columns=["InvoiceNo", "StockCode", "Description", "Quantity",
                                       "InvoiceDate", "UnitPrice", "CustomerID", "Country"])


@pytest.fixture
def transactions():
    return frame([
        ["1", "A", "item", 2, "2011-01-01", 5, 10, "UK"],
        ["1", "A", "item", 2, "2011-01-01", 5, 10, "UK"],  # exact duplicate
        ["C2", "A", "item", -1, "2011-01-02", 5, 10, "UK"],
        ["3", "A", "item", 1, "2011-02-01", 8, None, "UK"],
        ["4", "A", "item", 1, "bad-date", 5, 10, "UK"],
        ["5", "A", "item", 1, "2011-01-01", 0, 10, "UK"],
        ["6", "A", "item", 0, "2011-01-01", 5, 10, "UK"],
        ["C7", "A", "item", 2, "2011-01-02", 3, 10, "UK"],
        ["8", "A", "item", -1, "2011-02-01", 2, None, "UK"],
        ["9", "A", "item", "broken", "2011-01-01", 5, 10, "UK"],
    ])


def test_cleaning_accounts_for_every_row_and_normalizes_cancellation(transactions):
    sales, returns, audit = clean_transactions(transactions)
    assert len(sales) == 2
    assert len(returns) == 3
    assert audit["duplicates_removed"] == 1
    assert audit["invalid_dates"] == 1
    assert audit["invalid_numeric_or_keys"] == 1
    assert audit["nonpositive_prices"] == 1
    assert audit["zero_quantities"] == 1
    assert sum(audit["partition"].values()) == len(transactions)
    assert sales["Revenue"].sum() == 18
    assert returns["Revenue"].sum() == -13
    assert audit["positive_quantity_cancellations"] == 1


def test_anonymous_sales_stay_in_eda_but_not_rfm(transactions):
    sales, _, _ = clean_transactions(transactions)
    rfm, snapshot = build_rfm(sales)
    assert len(rfm) == 1
    assert rfm.iloc[0]["Monetary"] == 10
    assert rfm.iloc[0]["Frequency"] == 1
    assert rfm.iloc[0]["Recency"] == 32
    assert snapshot == pd.Timestamp("2011-02-02")


def test_frequency_counts_invoices_not_line_items():
    raw = frame([
        ["1", "A", "a", 1, "2011-01-01", 3, 10, "UK"],
        ["1", "B", "b", 1, "2011-01-01", 5, 10, "UK"],
        ["2", "A", "a", 2, "2011-02-01", 3, 10, "UK"],
    ])
    rfm, _ = build_rfm(clean_transactions(raw)[0])
    assert rfm.iloc[0]["Frequency"] == 2
    assert rfm.iloc[0]["Monetary"] == 14


def test_monthly_net_reconciles_and_includes_return_only_month(transactions):
    sales, returns, _ = clean_transactions(transactions)
    result = monthly_summary(sales, returns).set_index("month")
    assert result.loc["2011-01", "grossRevenue"] == 10
    assert result.loc["2011-01", "returnValue"] == 11
    assert result.loc["2011-01", "netRevenue"] == -1
    assert result["netRevenue"].sum() == 5


def test_cohort_unobserved_cells_are_null_not_zero():
    raw = frame([
        ["1", "A", "a", 1, "2011-01-01", 3, 10, "UK"],
        ["2", "A", "a", 1, "2011-02-01", 3, 10, "UK"],
        ["3", "A", "a", 1, "2011-02-02", 3, 20, "UK"],
    ])
    rows = cohort_retention(clean_transactions(raw)[0])
    january = next(r for r in rows if r["cohort"] == "2011-01")
    february = next(r for r in rows if r["cohort"] == "2011-02")
    assert january["retention"][1] == 1
    assert february["retention"][1] is None


def test_required_columns_fail_loudly():
    with pytest.raises(ValueError, match="Missing required columns"):
        clean_transactions(pd.DataFrame({"Quantity": [1]}))
