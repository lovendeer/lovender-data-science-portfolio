# Measured churn findings

## Contracts are associated with churn, not proven causes
Month-to-month churn is 42.7% (3,875 sample customers), versus 2.8% on two-year contracts (1,695). Selection, tenure and service mix can confound this comparison.

## Ranking exceeds a prevalence baseline in this sample
Logistic regression wins validation AP. Frozen test AP is 0.622 versus prevalence 0.265; test ROC AUC is 0.832. This is not evidence of production retention uplift.

## Classification trades false alarms against missed churn
At threshold 0.495, frozen test precision is 61.4%, recall 53.2%; 125 false positives and 175 false negatives. An operational cutoff needs explicit cost and capacity inputs.

## Missing bills are retained, not fabricated as zero
11 blank TotalCharges values, all 11 at zero tenure, are imputed using the training-only median. Missing does not prove a zero bill.

## Limitations
- IBM fictional/synthetic sample customers; public source does not establish real operator observational provenance. Educational portfolio demonstration, not a client deployment.
- No snapshot dates or longitudinal history: random stratified holdout, not an out-of-time forecast. Service variables may be contemporaneous with last-month churn; operational timing must be audited before deployment.
- No causal identification or retention experiment. Contract, tenure and service associations do not prove reasons for churn or the effect of an intervention.
- One seeded split and a small fixed model comparison; no nested cross-validation, uncertainty intervals, external validation, drift monitoring or demonstrated business ROI.
- Distinct customer IDs can share identical coarse feature profiles; retained as different sample customers, not deduplicated as entities. This row-level split does not guarantee disjoint feature signatures or unseen-household generalization.
- F1 threshold ignores intervention cost, customer value and capacity. Probabilities are uncalibrated; fixed risk bands are descriptive, not production action rules.
- Gender and senior-citizen attributes are included in this teaching benchmark. Group metrics are exploratory, small-sample and not a fairness certification; assess legal basis, proxy effects, intersectional disparities and exclusion sensitivity before any operational use.
- IBM repository states Apache-2.0 for the code pattern; no independent CSV-specific license statement found. Reuse must preserve attribution and verify any applicable data rights.
