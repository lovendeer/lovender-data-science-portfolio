"""Reproducible UCI Online Retail accounting, customer segmentation and dashboard export.

Run from the repository root: python projects/retail/pipeline.py
No customer-level records or fitted model binaries are exported.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import platform
import time
from zipfile import ZipFile

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import scipy
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
if __package__:
    from .transfer import ranged_download
else:
    from transfer import ranged_download

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
REQUIRED = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
            "UnitPrice", "CustomerID", "Country"]
SEED = 42
MIRROR = "https://raw.githubusercontent.com/WanshikaGautam/OnlineRetailDataset/dabf7d7ad924b935dc6c4a9dcdbaf9acc9b75ad7/Online%20Retail.xlsx"
MIRROR_BYTES = 23739219


def download_dataset(cache: Path, refresh: bool = False, mirror: bool = False) -> tuple[Path, dict]:
    """Cache the original ZIP; validate its CRC and record a SHA-256 provenance hash."""
    cache.mkdir(parents=True, exist_ok=True)
    prior_manifest = cache / "provenance.json"
    # Reuse an explicitly sourced mirror cache without silently redownloading from
    # a different transport. A refresh still follows the caller's explicit choice.
    if not mirror and not refresh and not (cache / "online-retail.zip").exists() and prior_manifest.exists():
        prior = json.loads(prior_manifest.read_text(encoding="utf-8"))
        mirror = prior.get("transportUrl") == MIRROR and (cache / "mirror-online-retail.xlsx").is_file()
    if mirror:
        workbook = cache / "mirror-online-retail.xlsx"
        if refresh or not workbook.exists():
            ranged_download(MIRROR, workbook, MIRROR_BYTES)
        payload = workbook.read_bytes()
        with ZipFile(BytesIO(payload)) as bundle:
            if bundle.testzip() is not None:
                raise ValueError("Mirrored XLSX failed its CRC check")
        provenance = {"url": URL, "transportUrl": MIRROR,
                      "workbookSha256": hashlib.sha256(payload).hexdigest(), "workbookBytes": len(payload),
                      "transportNote": "Pinned third-party mirror of the UCI workbook used because the original UCI ZIP transfer was truncated in this environment. Byte equivalence to the unavailable original ZIP was not independently established; full row count, schema and analytical accounting were validated."}
        (cache / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
        return workbook, provenance
    archive = cache / "online-retail.zip"
    if refresh or not archive.exists():
        retry = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
        with requests.Session() as session:
            session.mount("https://", HTTPAdapter(max_retries=retry))
            response = session.get(URL, timeout=(30, 180))
            response.raise_for_status()
        payload = response.content
        with ZipFile(BytesIO(payload)) as bundle:
            if bundle.testzip() is not None:
                raise ValueError("Downloaded dataset ZIP failed its CRC check")
        temporary = archive.with_suffix(".download")
        temporary.write_bytes(payload)
        temporary.replace(archive)
    payload = archive.read_bytes()
    with ZipFile(BytesIO(payload)) as bundle:
        if bundle.testzip() is not None:
            raise ValueError("Cached dataset ZIP failed its CRC check")
        members = [name for name in bundle.namelist() if name.lower().endswith(".xlsx")]
        if len(members) != 1:
            raise ValueError("Expected exactly one XLSX workbook in the UCI archive")
        workbook = cache / "Online Retail.xlsx"
        workbook_bytes = bundle.read(members[0])
        workbook.write_bytes(workbook_bytes)
    provenance = {
        "url": URL, "archiveSha256": hashlib.sha256(payload).hexdigest(),
        "workbookSha256": hashlib.sha256(workbook_bytes).hexdigest(),
        "archiveBytes": len(payload), "workbookMember": members[0],
    }
    (cache / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    return workbook, provenance


def clean_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Partition every row once, then expose purchases and signed return/adjustment ledger.

    Missing customers are NOT discarded from sales EDA. Exact duplicate removal is a
    declared assumption, not proof that those rows were erroneous. Cancellation IDs
    force negative amounts, including anomalous positive-quantity cancellation rows.
    """
    missing = sorted(set(REQUIRED) - set(raw.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    data = raw[REQUIRED].copy()
    audit = {"raw_rows": len(data), "raw_missing_customer_rows": int(data.CustomerID.isna().sum()),
             "raw_missing_description_rows": int(data.Description.isna().sum())}
    partition = {}
    duplicate = data.duplicated(keep="first")
    partition["duplicates_removed"] = int(duplicate.sum())
    data = data.loc[~duplicate].copy()
    data["InvoiceDate"] = pd.to_datetime(data.InvoiceDate, errors="coerce")
    bad_date = data.InvoiceDate.isna()
    partition["invalid_dates"] = int(bad_date.sum())
    data = data.loc[~bad_date].copy()
    for column in ["Quantity", "UnitPrice"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    for column in ["InvoiceNo", "StockCode"]:
        data[column] = data[column].astype("string").str.strip()
    bad_key = data[["InvoiceNo", "StockCode"]].isna().any(axis=1)
    bad_key |= data.InvoiceNo.eq("").fillna(False) | data.StockCode.eq("").fillna(False)
    numeric_valid = np.isfinite(data[["Quantity", "UnitPrice"]]).all(axis=1)
    bad_numeric = ~numeric_valid | bad_key
    partition["invalid_numeric_or_keys"] = int(bad_numeric.sum())
    data = data.loc[~bad_numeric].copy()
    bad_price = data.UnitPrice.le(0)
    partition["nonpositive_prices"] = int(bad_price.sum())
    data = data.loc[~bad_price].copy()
    zero_quantity = data.Quantity.eq(0)
    partition["zero_quantities"] = int(zero_quantity.sum())
    data = data.loc[~zero_quantity].copy()
    data["CustomerID"] = data.CustomerID.astype("string").str.replace(r"\.0$", "", regex=True).str.strip()
    data.loc[data.CustomerID.eq(""), "CustomerID"] = pd.NA
    data["Country"] = data.Country.fillna("Unknown").astype(str)
    cancelled = data.InvoiceNo.str.upper().str.startswith("C").fillna(False)
    is_return = cancelled | data.Quantity.lt(0)
    audit["cancellation_rows"] = int(cancelled.sum())
    audit["negative_quantity_non_cancellation_rows"] = int((~cancelled & data.Quantity.lt(0)).sum())
    audit["positive_quantity_cancellations"] = int((cancelled & data.Quantity.gt(0)).sum())
    data["Revenue"] = data.Quantity * data.UnitPrice
    data.loc[is_return, "Revenue"] = -data.loc[is_return, "Revenue"].abs()
    sales, returns = data.loc[~is_return].copy(), data.loc[is_return].copy()
    partition["return_or_adjustment_rows"] = len(returns)
    partition["purchase_rows"] = len(sales)
    audit.update(partition)
    audit["partition"] = partition
    audit["purchase_missing_customer_rows"] = int(sales.CustomerID.isna().sum())
    audit["identified_purchase_rows"] = int(sales.CustomerID.notna().sum())
    audit["gross_purchase_revenue"] = float(sales.Revenue.sum())
    audit["return_adjustment_value"] = float(-returns.Revenue.sum())
    audit["net_ledger_revenue"] = float(sales.Revenue.sum() + returns.Revenue.sum())
    assert sum(partition.values()) == len(raw), "Cleaning partition must reconcile to input"
    return sales, returns, audit


def monthly_summary(sales: pd.DataFrame, returns: pd.DataFrame) -> pd.DataFrame:
    purchases = sales.assign(month=sales.InvoiceDate.dt.strftime("%Y-%m"))
    refunds = returns.assign(month=returns.InvoiceDate.dt.strftime("%Y-%m"))
    gross = purchases.groupby("month").agg(grossRevenue=("Revenue", "sum"), orders=("InvoiceNo", "nunique"))
    returned = -refunds.groupby("month").Revenue.sum().rename("returnValue")
    result = gross.join(returned, how="outer").fillna(0).sort_index()
    result["netRevenue"] = result.grossRevenue - result.returnValue
    result["orders"] = result.orders.astype(int)
    return result.reset_index()


def build_rfm(sales: pd.DataFrame) -> tuple[pd.DataFrame, pd.Timestamp]:
    if sales.empty:
        raise ValueError("No valid purchases available for RFM")
    snapshot = sales.InvoiceDate.max().normalize() + pd.Timedelta(days=1)
    identified = sales.loc[sales.CustomerID.notna()]
    if identified.empty:
        raise ValueError("No identified purchase customers available for RFM")
    rfm = identified.groupby("CustomerID").agg(
        LastPurchase=("InvoiceDate", "max"), Frequency=("InvoiceNo", "nunique"), Monetary=("Revenue", "sum"))
    rfm["Recency"] = (snapshot - rfm.LastPurchase.dt.normalize()).dt.days
    rfm = rfm[["Recency", "Frequency", "Monetary"]].copy()
    # Percentile ranks preserve ties, unlike qcut(rank(method='first')).
    r = np.ceil((1 - rfm.Recency.rank(pct=True, method="average")) * 5).clip(1, 5)
    f = np.ceil(rfm.Frequency.rank(pct=True, method="average") * 5).clip(1, 5)
    m = np.ceil(rfm.Monetary.rank(pct=True, method="average") * 5).clip(1, 5)
    rfm["RScore"], rfm["FScore"], rfm["MScore"] = r.astype(int), f.astype(int), m.astype(int)
    rfm["Segment"] = np.select(
        [(r >= 4) & (f >= 4) & (m >= 4), (r <= 2) & (f >= 3),
         (r >= 4) & (f <= 2), f >= 3],
        ["Champions", "At-risk repeat", "Recent low-frequency", "Loyal / repeat"],
        default="Occasional / lapsed")
    return rfm, snapshot


def cohort_retention(sales: pd.DataFrame) -> list[dict]:
    """Observed repurchase by first-seen month, not acquisition or survival estimates."""
    identified = sales.loc[sales.CustomerID.notna(), ["CustomerID", "InvoiceDate"]].copy()
    if identified.empty:
        return []
    identified["month"] = identified.InvoiceDate.dt.to_period("M")
    identified["cohort"] = identified.groupby("CustomerID").month.transform("min")
    identified["age"] = identified.month.astype("int64") - identified.cohort.astype("int64")
    active = identified.groupby(["cohort", "age"]).CustomerID.nunique()
    sizes = identified.groupby("cohort").CustomerID.nunique()
    final_month = sales.InvoiceDate.max().to_period("M")
    width = int(final_month.ordinal - sizes.index.min().ordinal) + 1
    return [{"cohort": str(cohort), "customers": int(size),
             "retention": [float(active.get((cohort, age), 0) / size)
                           if age <= final_month.ordinal - cohort.ordinal else None
                           for age in range(width)]}
            for cohort, size in sizes.items()]


def fit_clusters(rfm: pd.DataFrame) -> tuple[pd.DataFrame, list[dict], list[dict]]:
    """Select k on a fixed customer sample's silhouette in log1p/standardized RFM space."""
    features = ["Recency", "Frequency", "Monetary"]
    scaled = StandardScaler().fit_transform(np.log1p(rfm[features]))
    scores, candidates = [], {}
    with threadpool_limits(limits=1):
        for k in range(2, 7):
            model = KMeans(n_clusters=k, random_state=SEED, n_init=20)
            labels = model.fit_predict(scaled)
            scores.append({"k": k, "silhouette": float(silhouette_score(
                scaled, labels, sample_size=min(2000, len(rfm)), random_state=SEED)),
                "inertia": float(model.inertia_),
                "daviesBouldin": float(davies_bouldin_score(scaled, labels)),
                "calinskiHarabasz": float(calinski_harabasz_score(scaled, labels))})
            candidates[k] = labels
    best = max(scores, key=lambda row: row["silhouette"])
    labeled = rfm.assign(Cluster=candidates[best["k"]])
    profiles = labeled.groupby("Cluster").agg(
        customers=("Monetary", "size"), recencyDays=("Recency", "median"),
        orders=("Frequency", "median"), monetary=("Monetary", "median"), revenue=("Monetary", "sum"))
    profiles = profiles.sort_values("monetary", ascending=False).reset_index()
    profiles["revenueShare"] = profiles.revenue / profiles.revenue.sum()
    profiles["customerShare"] = profiles.customers / profiles.customers.sum()
    profiles["label"] = profiles.apply(lambda row: (
        f"Cluster {int(row.Cluster)}: "
        + ("recent" if row.recencyDays <= rfm.Recency.median() else "lapsed")
        + (" repeat" if row.orders > 1 else " one-order")
    ), axis=1)
    return labeled, scores, records(profiles)


def records(frame: pd.DataFrame) -> list[dict]:
    """Pandas' JSON encoder converts numpy scalars to standard finite JSON numbers."""
    return json.loads(frame.to_json(orient="records", double_precision=10))


def make_report(raw: pd.DataFrame, provenance: dict) -> tuple[dict, dict[str, pd.DataFrame]]:
    sales, returns, audit = clean_transactions(raw)
    rfm, snapshot = build_rfm(sales)
    _, scores, clusters = fit_clusters(rfm)
    selected = max(scores, key=lambda row: row["silhouette"])
    monthly = monthly_summary(sales, returns)
    countries = sales.groupby("Country").agg(revenue=("Revenue", "sum"), orders=("InvoiceNo", "nunique"))
    countries = countries.sort_values("revenue", ascending=False).reset_index().rename(columns={"Country": "country"})
    baskets = sales.groupby("InvoiceNo").agg(value=("Revenue", "sum"), units=("Quantity", "sum"), lines=("StockCode", "size"))
    breaks = [0, 50, 100, 250, 500, 1000, 5000, np.inf]
    labels = ["0-50", "50-100", "100-250", "250-500", "500-1k", "1k-5k", "5k+"]
    bucket = pd.cut(baskets.value, breaks, labels=labels, right=False)
    distribution = bucket.value_counts(sort=False).rename_axis("basket").reset_index(name="orders")
    segments = rfm.groupby("Segment").agg(customers=("Monetary", "size"), revenue=("Monetary", "sum"))
    segments = segments.reset_index().rename(columns={"Segment": "segment"})
    cohorts = cohort_retention(sales)
    largest = clusters[0]
    uk_share = float(countries.loc[countries.country.eq("United Kingdom"), "revenue"].sum() / sales.Revenue.sum())
    missing_share = float(sales.loc[sales.CustomerID.isna(), "Revenue"].sum() / sales.Revenue.sum())
    repeat_share = float(rfm.Frequency.gt(1).mean())
    quantiles = {str(q): float(baskets.value.quantile(q)) for q in [0.5, 0.9, 0.95, 0.99]}
    audit.update({"identified_customers": len(rfm), "purchase_invoices": len(baskets),
                  "purchase_countries": len(countries), "anonymous_gross_revenue_share": missing_share,
                  "uk_gross_revenue_share": uk_share, "repeat_customer_share": repeat_share,
                  "basket_value_quantiles_gbp": quantiles, "snapshot_date": snapshot.date().isoformat()})
    period = f"{sales.InvoiceDate.min():%Y-%m-%d} to {sales.InvoiceDate.max():%Y-%m-%d}"
    report = {
        "slug": "retail", "title": "Retail & Customer Intelligence",
        "subtitle": "541,909 real transaction lines, audited sales accounting and interpretable customer segments.",
        "source": {"name": "UCI Online Retail — Daqing Chen (2015)", "url": URL,
                   "license": "CC BY 4.0", "note": "UCI DOI: 10.24432/C5BW33. UK non-store giftware retailer; amounts in GBP. Educational portfolio analysis. " + provenance.get("transportNote", "Downloaded from the official UCI archive."),
                   "transport": provenance.get("transportUrl", URL)},
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "overview": {"rows": len(raw), "cleanRows": len(sales), "features": 6,
                     "fields": len(REQUIRED), "period": period},
        "kpis": [
            {"label": "Gross purchase revenue", "value": round(audit["gross_purchase_revenue"], 2), "unit": "GBP", "detail": "Positive purchases, including anonymous customers; before returns."},
            {"label": "Net signed ledger", "value": round(audit["net_ledger_revenue"], 2), "unit": "GBP", "detail": "Gross minus returns / adjustments; not audited accounting revenue."},
            {"label": "Identified customers", "value": len(rfm), "detail": "Customers with at least one valid purchase."},
            {"label": "Repeat customers", "value": round(repeat_share * 100, 2), "unit": "%", "detail": "More than one distinct purchase invoice in this window."},
            {"label": "Cluster silhouette", "value": round(selected["silhouette"], 4), "detail": "Fixed random sample of up to 2,000 customers. Not prediction accuracy."}],
        "quality": [{"label": key.replace("_", " ").capitalize(), "value": audit[key]}
                    for key in ["raw_rows", "duplicates_removed", "invalid_dates", "invalid_numeric_or_keys",
                                "nonpositive_prices", "zero_quantities", "return_or_adjustment_rows",
                                "purchase_missing_customer_rows", "identified_purchase_rows", "purchase_rows"]],
        "insights": [
            {"title": "Separate sales opportunity from ledger adjustments", "body": f"Valid gross purchases total £{audit['gross_purchase_revenue']:,.2f}; signed returns / adjustments total £{audit['return_adjustment_value']:,.2f}. Their difference is £{audit['net_ledger_revenue']:,.2f}; unmatched adjustments are not a product return rate."},
            {"title": "Anonymous sales materially limit CRM coverage", "body": f"{missing_share:.1%} of gross purchase revenue has no customer ID. These sales remain in EDA but cannot be assigned to RFM or retention cohorts."},
            {"title": "A concentrated, UK-led customer base", "body": f"The UK accounts for {uk_share:.1%} of gross purchase revenue. The highest-median-value cluster contains {largest['customerShare']:.1%} of identified customers and {largest['revenueShare']:.1%} of their observed gross purchases."},
            {"title": "Use robust basket summaries", "body": f"Median invoice value is £{quantiles['0.5']:,.2f}, versus a 99th percentile of £{quantiles['0.99']:,.2f}. Large wholesale-like invoices make the average an incomplete picture."}],
        "charts": [
            {"id": "monthly-revenue", "title": "Monthly gross and net purchase ledger", "type": "line", "xKey": "month", "yKey": "grossRevenue", "series": ["grossRevenue", "netRevenue", "returnValue"], "data": records(monthly), "note": "December 2011 ends on December 9; compare complete months only. Return value is shown as a positive deduction."},
            {"id": "monthly-orders", "title": "Purchase invoices by month", "type": "bar", "xKey": "month", "yKey": "orders", "data": records(monthly[["month", "orders"]]), "note": "Distinct positive-purchase invoices, not line counts."},
            {"id": "country-revenue", "title": "Top 10 countries by gross purchase revenue", "type": "bar", "xKey": "country", "yKey": "revenue", "data": records(countries.head(10))},
            {"id": "rfm-segments", "title": "Rule-based RFM customer segments", "type": "bar", "xKey": "segment", "yKey": "customers", "data": records(segments), "note": "Tie-preserving percentile ranks. Business labels are heuristic, not validated personas."},
            {"id": "basket-distribution", "title": "Purchase invoice value distribution (GBP)", "type": "bar", "xKey": "basket", "yKey": "orders", "data": records(distribution), "note": "Left-inclusive bands; positive-purchase invoices only."},
            {"id": "k-selection", "title": "K-means k selection", "type": "line", "xKey": "k", "yKey": "silhouette", "data": scores, "note": "k=2–6; choose highest sampled silhouette. Other diagnostics retained in findings."},
            {"id": "cluster-profile", "title": "Aggregate cluster profiles", "type": "scatter", "xKey": "recencyDays", "yKey": "monetary", "data": clusters, "note": "Each point is a cluster median, not an individual customer. Monetary is gross observed spend, not lifetime value."}],
        "models": [{"name": "Log-scaled RFM K-means", "metrics": {
            "selectedK": selected["k"], "silhouette": selected["silhouette"],
            "daviesBouldin": selected["daviesBouldin"], "calinskiHarabasz": selected["calinskiHarabasz"],
            "inertia": selected["inertia"], "customers": len(rfm), "silhouetteSample": min(2000, len(rfm))},
            "note": "log1p(R,F,M), StandardScaler, seed 42, n_init=20. k selected on the same observed window; internal separation diagnostics, not held-out predictive performance."}],
        "methodology": [
            "Fetch the official UCI archive or an explicitly requested commit-pinned workbook mirror; validate ZIP/XLSX CRC and retain the actual transport URL, SHA-256 provenance and environment versions.",
            "Remove exact duplicate rows; sequentially quarantine invalid dates, nonfinite numeric values / missing invoice or stock keys, nonpositive prices and zero quantities. Counts partition all input rows.",
            "Treat C-prefixed invoice IDs or negative quantities as signed returns/adjustments. Cancellation amounts are always negative; keep gross purchases and return deductions separately.",
            "Retain missing descriptions and anonymous buyers in EDA. Restrict customer models and cohorts to known IDs; exclude returns from purchase-based RFM.",
            "RFM: days since latest purchase at one day after the dataset's latest purchase date; frequency = distinct invoices; monetary = observed gross purchase spend.",
            "Use tie-preserving percentile ranks for rule-based RFM segments; use log1p and standardized RFM for seeded K-means, evaluating k=2 through 6 with fixed-sample silhouette.",
            "Cohorts use first observed purchase month; unobserved future cells are null. No customer identifiers, raw transactions or model binaries are published."],
        "limitations": [
            "Historical, single-retailer, UK-dominated 2010–2011 data; not a current market estimate or a client deployment.",
            "December 2011 is partial; the December 2010 cohort is left-censored and may contain established customers. Recent cohorts are right-censored.",
            "Returns and stock/account adjustments cannot reliably be linked to original purchases; net ledger is not audited revenue, margin or a true return rate.",
            "Anonymous customers are excluded from segmentation; gross-spend RFM may overstate value for heavy returners. No CLV, causal uplift, churn probability or prediction accuracy is claimed.",
            "K-means assumes distance-based, broadly spherical groups. Results depend on scaling, k search range and unusual wholesale buyers; labels require business validation.",
            "Exact duplicate removal can remove legitimate identical line items; this explicit assumption affects totals. No inflation, VAT, shipping or currency conversion adjustment is applied.",
            "Positive shipping, manual and service lines are retained; the totals describe valid transaction value, not merchandise-only sales."],
        "cohorts": {"definition": "Fraction of each first-observed purchase-month cohort purchasing again at month age; month 0 = 1.", "partialFinalMonth": "2011-12", "data": cohorts},
        "audit": audit, "provenance": provenance, "clusterProfiles": clusters,
        "environment": {"python": platform.python_version(), "pandas": pd.__version__,
                        "numpy": np.__version__, "scikitLearn": sklearn.__version__, "scipy": scipy.__version__,
                        "openpyxl": version("openpyxl"), "requests": requests.__version__,
                        "threadpoolctl": version("threadpoolctl")},
    }
    tables = {"monthly": monthly, "countries": countries, "rfm_segments": segments,
              "basket_distribution": distribution, "cluster_selection": pd.DataFrame(scores),
              "cluster_profiles": pd.DataFrame(clusters)}
    return report, tables


def save_report(report: dict, tables: dict[str, pd.DataFrame], output: Path, dashboard: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    dashboard.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False)
    (output / "findings.json").write_text(text, encoding="utf-8")
    dashboard.write_text(text, encoding="utf-8")
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False)
    cohort_rows = report["cohorts"]["data"]
    pd.DataFrame([{**{"cohort": row["cohort"], "customers": row["customers"]},
                   **{f"month_{i}": value for i, value in enumerate(row["retention"])}}
                  for row in cohort_rows]).to_csv(output / "cohort_retention.csv", index=False)
    summary = "# Computed retail findings\n\n" + "\n\n".join(
        f"## {item['title']}\n\n{item['body']}" for item in report["insights"])
    summary += "\n\n## Caveats\n\n" + "\n".join(f"- {item}" for item in report["limitations"])
    (output / "findings.md").write_text(summary + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=HERE / "data" / "raw")
    parser.add_argument("--output", type=Path, default=HERE / "outputs")
    parser.add_argument("--dashboard", type=Path, default=ROOT / "public" / "data" / "retail.json")
    parser.add_argument("--refresh", action="store_true", help="Redownload original archive")
    parser.add_argument("--mirror", action="store_true", help="Use disclosed, pinned GitHub XLSX mirror when UCI transfer fails")
    args = parser.parse_args()
    start = time.perf_counter()
    workbook, provenance = download_dataset(args.cache, args.refresh, mirror=args.mirror)
    raw = pd.read_excel(workbook, engine="openpyxl")
    if len(raw) != 541909:
        raise ValueError(f"Unexpected UCI workbook row count: {len(raw):,}; expected 541,909")
    report, tables = make_report(raw, provenance)
    report["runSeconds"] = round(time.perf_counter() - start, 3)
    save_report(report, tables, args.output, args.dashboard)
    print(json.dumps({"output": str(args.output), "rows": len(raw), "audit": report["audit"],
                      "model": report["models"][0], "seconds": report["runSeconds"]}, indent=2))


if __name__ == "__main__":
    main()
