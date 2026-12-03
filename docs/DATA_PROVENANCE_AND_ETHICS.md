# Data provenance and ethics

Verified against public primary sources on **27 October 2026**. This document separates source facts, license obligations, and the portfolio's stricter publication rules. It is not legal advice or a claim that the projects are production-ready.

## Scope and public-hosting boundary

The user authorizes public hosting of the portfolio. Publish analysis code, documentation, aggregate charts, and explicitly fictional demonstrations—not raw customer-level records. Public availability of a source is not a reason to republish every field or to claim real-world consent, privacy compliance, representativeness, or business impact.

These projects demonstrate methods using **historical UK retail transactions**, **historical Washington, D.C. bike rentals**, and **IBM fictional telco sample customers**. None measures Kenya's current retail, mobility, or telecommunications market. A Kenya-focused motivation may explain transferable questions, but must not relabel the observations, convert currencies silently, or imply deployment with Kenyan customers.

## 1. Retail analytics: UCI Online Retail, dataset 352

### Verified provenance and license

- Creator/citation: **Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33.** [1]
- UCI describes transactions from **1 December 2010 through 9 December 2011**, for a UK-based, registered, non-store online retailer selling mainly all-occasion gifts; many customers are wholesalers. UCI lists 541,909 instances. Prices are in **sterling**, not Kenyan shillings. [1]
- Download: https://archive.ics.uci.edu/static/public/352/online+retail.zip ; source workbook: `Online Retail.xlsx`. [1]
- The official dataset page explicitly licenses the dataset under **Creative Commons Attribution 4.0 International (CC BY 4.0)**. This is not a noncommercial-only or research-only license. Sharing and adaptation, including commercial use, require appropriate attribution, a license link, and disclosure of changes. Do not imply creator endorsement or impose additional restrictions on licensed material. Privacy and other rights may remain relevant. [1, 4]

### Interpretation and ethical limitations

- This is one historical retailer, with a wholesale-heavy customer mix—not a representative sample of all UK consumers or Kenyan businesses. Seasonality, catalogue, pricing, and channels have changed since collection.
- `CustomerID` is a pseudonymous linkage key, not proof of irreversible anonymization. Exact invoice identifiers, timestamps, purchase combinations, and small country groups can expose distinctive histories. Do not attempt re-identification or join to external personal records.
- Define cancellations, returns, nonpositive quantity/price handling, duplicate rules, and missing-customer handling explicitly. Invoice numbers beginning with `c` denote cancellation. Publish gross versus net revenue definitions; do not describe transaction value as profit. [1]
- Inspect actual missingness rather than trusting catalogue metadata: a source page's summary is not a substitute for validation of the downloaded workbook.
- RFM segments describe observed transactions and chosen cutoffs, not customers' intrinsic worth. Avoid stigmatizing labels or claims of improved retention without an intervention study.
- For future-repeat-purchase or revenue prediction, compute features only through an explicit observation cutoff. Keep future invoices out of recency/frequency/monetary features and training preprocessing; use a separate outcome window. A retrospective segmentation alone is not prospective validation.

### Public artifact rule

Use monthly/product/segment aggregates with customer identifiers removed and small groups suppressed or combined. Do not ship customer-level RFM tables, invoice histories, raw spreadsheets, or row-level drill-through in the dashboard, downloadable assets, browser bundle, or notebook output. Link to the upstream source for reproduction instead.

## 2. Demand forecasting: UCI Bike Sharing, dataset 275

### Verified provenance and license

- Dataset citation: **Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894.** [2]
- The archive's `Readme.txt` identifies **Capital Bikeshare in Washington, D.C., USA**, and historical logs for **2011–2012**, aggregated to hourly and daily rental counts. It says weather information was extracted from Freemeteo; holiday features use a D.C. holiday schedule. These are not Nairobi trips or contemporary Kenyan weather/calendar data. [2, 3]
- Download: https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip ; members verified directly: `Readme.txt`, `hour.csv`, `day.csv`. [3]
- The official UCI page explicitly specifies **CC BY 4.0**. Its attribution, change-notice, non-endorsement, and no-additional-restrictions obligations apply. [2, 4]
- The archive's license section additionally requests citation of **Fanaee-T, Hadi, and Gama, João (2013), “Event labeling combining ensemble detectors and background knowledge,” Progress in Artificial Intelligence, https://doi.org/10.1007/s13748-013-0040-3** when used in publications. Retain both this paper citation and the UCI dataset citation. [3]

### Interpretation and ethical limitations

- These files contain system-level counts, not individual journeys or station-level service coverage. Rental counts measure realized use under the historic system's availability constraints, not unconstrained demand or the mobility needs of nonusers.
- Do not infer emissions savings, health improvements, equitable access, or optimal station placement from count forecasting alone. Access, pricing, capacity, system growth, and exceptional events can confound weather/season associations.
- **Leakage:** `cnt = casual + registered`. Exclude contemporaneous `casual` and `registered` from a model predicting `cnt`. They are outcome components, not advance forecasting inputs. Treat `instant` as a record index, not evidence of a portable causal effect. [2, 3]
- Split chronologically, fit transformations on training data only, and construct lag/rolling features from observations available before each prediction. Do not randomly split overlapping hourly/daily representations of the same period across train and test.
- State the forecast horizon and weather availability assumption. Actual weather recorded for a future period is not known in advance; a model using it is a conditional retrospective model unless an operational weather forecast is supplied.
- Metadata warning: the UCI page and archive README disagree on season labels and temperature normalization descriptions; the UCI page's instance count also differs from the README's hourly count. Validate the actual CSV, preserve coded values until checked, and disclose the mapping used rather than silently inventing seasonal labels or Celsius conversions. [2, 3]

### Public artifact rule

Aggregate time-series charts and held-out forecast/error summaries are appropriate. Do not add external person-level trip traces. Identify the historical dates and system on every demand story; a public demo is not a live operational feed.

## 3. Churn classification: IBM Telco Customer Churn

### Verified provenance and license evidence

- Source repository: https://github.com/IBM/telco-customer-churn-on-icp4d . Its README explicitly loads the CSV supplied in `data/Telco-Customer-Churn.csv`. [5]
- Exact download: https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv . Direct inspection found **7,043 records and 21 columns**, including `customerID`, `gender`, `SeniorCitizen`, billing/service fields, and the `Churn` label. These are source dimensions, not model-performance metrics. [6]
- Retrieved CSV SHA-256: `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`. The `master` URL is mutable; record the actual downloaded checksum and a commit-pinned URL in future build manifests rather than assuming all future downloads are identical.
- IBM's official Cognos documentation describes its Telco churn sample as tracking a **fictional telco company**, with churn indicating departure within the last month. Treat this portfolio's records as fictional sample customers, not evidence from a real operator or client engagement. That documentation also describes a richer, multi-file sample: do not assume its extra fields, geography, dates, or scores exist in this 21-column CSV. The CSV itself does not establish a current real-world collection period. [6, 7]
- The repository's actual **`LICENSE` is Apache License 2.0**, verified directly—not inferred from a GitHub badge or a third-party mirror. The README says the **code pattern** is Apache-2.0 and separately supplied third-party objects retain their own licenses. [5, 8]
- **Scope caveat:** the reviewed root and `data/` listings expose a repository-level license, not a separate dataset-specific license statement. Describe this accurately as “IBM sample CSV distributed in an Apache-2.0 repository”; do not invent a CC0, CC BY, public-domain, or independently verified dataset-specific grant. Prefer upstream retrieval and derived aggregate demonstrations over repackaging the raw CSV. Recheck provenance/terms if raw-data redistribution becomes necessary. [8, 9]

### Redistribution obligations

If distributing Apache-covered source, copied code, or derivative files, supply the full Apache-2.0 license, preserve applicable attribution/copyright notices, prominently mark modified files, and reproduce applicable upstream `NOTICE` attributions if present. No root `NOTICE` was visible in the reviewed repository listing; recheck the exact version reused. A hyperlink alone is not a substitute for supplying the license when distributing covered work. Apache-2.0 does not grant IBM trademark endorsement rights and provides no warranty. Do not label all third-party inputs with the portfolio code's own license. [8, 9]

### Interpretation, leakage, and fairness

- This is a static sample for classification, not a documented longitudinal causal study. An association between contract type and churn does not establish that changing a customer's contract will prevent churn. Feature importance and model explanations are not causal treatment effects.
- Exclude `customerID` from predictors and `Churn` from all feature construction. Split before learning imputations, encodings, feature selection, resampling, or tuning; keep the final test set untouched. No label-derived or post-departure fields may enter a prediction.
- Define the intended prediction time. Billing totals, tenure, and service information must have been available at that time; the CSV does not provide enough timestamp history to establish a prospective production evaluation. Do not market a retrospective classifier as a validated early-warning system.
- `gender` and `SeniorCitizen` raise fairness concerns. `SeniorCitizen` is a binary indicator, not a continuous age measurement; the sample's binary gender categories do not represent all gender identities. Do not invent exact ages or extrapolate fairness to unrepresented groups.
- For an ethical demonstration, prefer excluding gender and senior status from operational scoring and retain them only in controlled fairness evaluation where justified. Compare subgroup sample sizes, error rates, recall/false-positive rates, and calibration, with uncertainty and small-cell protections. Removing these features does not guarantee fairness because other inputs can act as proxies.
- Sample-only fairness results cannot establish equitable treatment of real Kenyan subscribers. Never use the demo to deny service, change prices, or target vulnerable groups. Retention outreach can be tested as a hypothetical use case; reduced churn, incremental revenue, and offer effectiveness require prospective evidence.

### Public artifact rule

Publish aggregate cohort results and synthetic example inputs only. Do not expose sample `customerID` values, customer-level predictions, full feature rows, or demographic small-cell drill-through. Label synthetic scenarios and historical sample evaluations visibly. Do not solicit real customers' personal information through a public scoring form.

## Shared publication and production checklist

1. **Attribution:** include creator, source link, license link, and changes made in each project README and a visible dashboard data-source panel. Retain the Bike Sharing paper citation. Keep third-party terms distinct from the portfolio's code license.
2. **Safe public build:** serve only allowlisted aggregate artifacts. Check JavaScript bundles, JSON/CSV downloads, notebook outputs, screenshots, tooltips, browser network responses, logs, and embedded dashboard data—not only what the screen initially displays. Hiding a table in the UI does not remove its payload.
3. **Minimize disclosure:** suppress or combine very small groups; choose and document a threshold appropriate to the context rather than claiming that one threshold guarantees anonymity. Review differencing risks across filters. No re-identification or external personal-data joins.
4. **Reproducibility:** record retrieval time, source URL, file checksum, schema validation, exclusion rules, observation windows, split boundaries, and preprocessing. Findings describe the evaluated data and assumptions, not all consumers or markets.
5. **Claims:** distinguish observed association, predictive performance, hypothetical scenario, and causal effect. Publish performance or impact numbers only after a reproducible evaluation; do not invent deployment, savings, revenue, retention lift, or customer adoption.
6. **Demo versus production:** a hosted portfolio demonstrates software and analytical workflow, not operational approval. Real use needs an appropriate legal basis and privacy review, local representative data, time-valid validation, security/access controls, monitoring and drift checks, fairness review, human oversight, and a documented incident/rollback process. Public-hosting authorization does not waive source-license conditions or authorize processing real personal data.

## Recommended resume-safe wording

Use the following only once the named work is actually implemented; add evaluation numbers later only when verified.

- **Retail:** “Built a reproducible retail analytics and RFM segmentation workflow using UCI's historical UK Online Retail dataset, with explicit returns handling and aggregate-only public reporting.”
- **Demand:** “Developed a time-aware bike-rental forecasting case study on 2011–2012 Washington, D.C. Capital Bikeshare data, documenting target leakage and forecast-input assumptions.”
- **Churn:** “Built an explainable churn-classification demonstration using IBM fictional telco sample data, with held-out evaluation design and age/gender fairness checks.”
- **Deployment:** “Published interactive portfolio demonstrations with source attribution and documented privacy and production-readiness limitations.” Use “published” only after hosting is verified.

Do not claim to have worked for IBM, Capital Bikeshare, or the retailer; served a Kenyan client; processed current Kenyan customer records; deployed a production decision system; or achieved business improvements on the basis of these sample projects.

## Primary-source references

- **[1] UCI Online Retail:** https://archive.ics.uci.edu/dataset/352/online+retail ; DOI: https://doi.org/10.24432/C5BW33 ; archive: https://archive.ics.uci.edu/static/public/352/online+retail.zip
- **[2] UCI Bike Sharing:** https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset ; DOI: https://doi.org/10.24432/C5W894
- **[3] Bike Sharing archive and embedded `Readme.txt`:** https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip ; requested paper: https://doi.org/10.1007/s13748-013-0040-3
- **[4] Creative Commons CC BY 4.0 terms:** https://creativecommons.org/licenses/by/4.0/ ; legal code: https://creativecommons.org/licenses/by/4.0/legalcode
- **[5] IBM repository README:** https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/README.md
- **[6] IBM source CSV:** https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv
- **[7] IBM official fictional Telco sample description:** https://www.ibm.com/docs/en/cognos-analytics/11.1.0?topic=samples-telco-customer-churn
- **[8] IBM repository LICENSE, full text verified:** https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/LICENSE
- **[9] IBM repository listings reviewed for license scope:** https://api.github.com/repos/IBM/telco-customer-churn-on-icp4d/contents ; https://api.github.com/repos/IBM/telco-customer-churn-on-icp4d/contents/data?ref=master
