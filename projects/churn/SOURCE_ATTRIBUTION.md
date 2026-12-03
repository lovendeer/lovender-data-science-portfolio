# Source and rights evidence

Checked 27 October 2026. This is an independently written analysis of IBM's public sample; it is not an IBM product, endorsement, or real-client case study.

## Exact source

- Dataset: [IBM Telco-Customer-Churn.csv](https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv)
- Repository: [IBM/telco-customer-churn-on-icp4d](https://github.com/IBM/telco-customer-churn-on-icp4d)
- Downloaded CSV: **970,457 bytes**, **7,043 rows**, **21 columns**.
- SHA-256: `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`.
- Upstream URL uses `master`; the pipeline rejects changed bytes rather than silently updating this pin. The hash identifies the analyzed content even if upstream changes.

## Fictional provenance, not real-world observation

[IBM Cognos documentation, “Telco customer churn”](https://www.ibm.com/docs/en/cognos-analytics/11.2.0?topic=samples-telco-customer-churn) states:

> This sample data module tracks a fictional telco company's customer churn based on various factors.

It also describes churn as departure within the last month. That documentation discusses an expanded related Cognos sample (including CLTV and spreadsheets), so it is contextual provenance—not evidence that this exact 21-column CSV was sampled from a live operator. The repository links the exact CSV as a teaching dataset. We conservatively describe these records as **IBM fictional/synthetic sample customers**, not real operator observations. No precise calendar window, geography, sampling design, or customer event chronology is established for this CSV.

## Licensing scope

The [repository LICENSE](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/LICENSE) is **Apache License 2.0**. The [README License section](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/README.md#license) states:

> This code pattern is licensed under the Apache Software License, Version 2. Separate third party code objects invoked within this code pattern are licensed by their respective providers pursuant to their own separate licenses.

No independent CSV-specific license statement was found in those checked sources. We report the repository's license with that qualification; we do **not** assert a separately verified CC0, public-domain, commercial-data, or dataset-specific grant. Verify applicable rights before redistributing or using the data commercially. Public download availability alone does not settle data licensing.

## Distribution boundary

The raw file is downloaded to a local temporary cache outside the project and is not included in distributable source or dashboard assets. No row-level IDs, row-level predictions, trained models, raw records, or secrets are exported. Only aggregate findings and metrics are distributed. New pipeline code is independent rather than copied from IBM's example notebook. Preserve this attribution and source links with the analysis.
