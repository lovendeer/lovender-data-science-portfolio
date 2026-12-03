# Presenting this portfolio in an interview

These are personal educational projects, built with AI-assisted development. Read, reproduce and adapt the analysis before presenting the work as a demonstration of personal proficiency. They are not evidence of paid ML deployments or additional KRA responsibilities.

## Retail Intelligence

**Question:** Where does revenue come from, which customers return, and how can purchasing behavior inform segmentation?

Explain why invoice cancellations, negative quantities, missing customer identifiers and duplicates need different treatments. Revenue across all purchases and revenue from identified customers do not necessarily share a denominator. Explain RFM: recency, frequency and monetary value. Discuss why transforming skewed features and scaling them matters for distance-based clustering. A silhouette score assesses cluster separation; it is not prediction accuracy and does not prove the segments will improve a campaign.

**Be prepared to discuss:** How would returns change net revenue? Why is the number of transactions not the number of customers? Why should a segmentation be validated over time? How would you measure the effect of a real retention campaign?

## Mobility Forecast

**Question:** How do demand patterns change through the week and seasons, and can prior observations improve next-day demand estimates?

Explain the time-based split before discussing scores. A random split can leak future patterns into training. Lag and rolling features must be shifted so the target day cannot enter its own features. A rolling one-step-ahead evaluation may use yesterday's observed demand as each test day arrives; it does not demonstrate a multi-week forecast made from a single starting date. Compare the trained model with a meaningful seasonal naive baseline, not only with zero or the global mean.

**Be prepared to discuss:** Which information is known when the forecast is issued? What changes when forecasting seven days ahead? How would uncertainty intervals help planning? Why might results from Washington, DC in 2011–2012 fail in Nairobi today?

## Retention Lab

**Question:** Which attributes are associated with churn in the sample, and how well can a classifier rank and flag cases on held-out data?

State that IBM's telco dataset contains fictional sample customers. Explain why blank numeric charges require inspection and why identifiers are not predictive features. Training, validation and test data serve different purposes. Threshold selection belongs on validation data, not the final test set. ROC AUC measures ranking; precision and recall depend on the classification threshold and class prevalence. A churn association does not establish that changing a contract or payment method will prevent churn.

**Be prepared to discuss:** What does an average-precision baseline mean? Which error is more costly? How would an intervention budget influence a threshold? How would you monitor subgroup performance, drift and feedback loops?

## Full-stack contribution

The frontend consumes compact, precomputed aggregate JSON from Python pipelines. Explain loading and error states, responsive layouts, chart/table alternatives, client-side exports and why model scores do not change when an exploratory chart is filtered. This architecture intentionally needs no live server, API key or customer database for a public demonstration. It is not a production model-serving system.

## Evidence to show

- The project README and its dataset attribution.
- The cleaning audit and its denominators.
- The notebook and Python pipeline.
- Split boundaries, baseline and held-out evaluation.
- Unit tests and shared dashboard contract tests.
- A limitation and a concrete next experiment, not only the best score.
