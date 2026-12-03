# Computed retail findings

## Separate sales opportunity from ledger adjustments

Valid gross purchases total £10,642,110.80; signed returns / adjustments total £893,979.73. Their difference is £9,748,131.07; unmatched adjustments are not a product return rate.

## Anonymous sales materially limit CRM coverage

16.5% of gross purchase revenue has no customer ID. These sales remain in EDA but cannot be assigned to RFM or retention cohorts.

## A concentrated, UK-led customer base

The UK accounts for 84.6% of gross purchase revenue. The highest-median-value cluster contains 38.5% of identified customers and 85.1% of their observed gross purchases.

## Use robust basket summaries

Median invoice value is £303.30, versus a 99th percentile of £4,821.17. Large wholesale-like invoices make the average an incomplete picture.

## Caveats

- Historical, single-retailer, UK-dominated 2010–2011 data; not a current market estimate or a client deployment.
- December 2011 is partial; the December 2010 cohort is left-censored and may contain established customers. Recent cohorts are right-censored.
- Returns and stock/account adjustments cannot reliably be linked to original purchases; net ledger is not audited revenue, margin or a true return rate.
- Anonymous customers are excluded from segmentation; gross-spend RFM may overstate value for heavy returners. No CLV, causal uplift, churn probability or prediction accuracy is claimed.
- K-means assumes distance-based, broadly spherical groups. Results depend on scaling, k search range and unusual wholesale buyers; labels require business validation.
- Exact duplicate removal can remove legitimate identical line items; this explicit assumption affects totals. No inflation, VAT, shipping or currency conversion adjustment is applied.
- Positive shipping, manual and service lines are retained; the totals describe valid transaction value, not merchandise-only sales.
