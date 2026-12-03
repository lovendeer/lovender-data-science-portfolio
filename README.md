# Lovender Kweyu · Data Science Portfolio

A professional CV and an evidence-backed analytics portfolio for **Lovender Hellen Kweyu**, Nairobi, Kenya. Designed for junior data scientist, data analyst and machine-learning internship applications in Kenya and internationally.

The portfolio pairs **Python analysis and model evaluation** with a **React exploration interface**. The dashboard displays actual, precomputed pipeline output—not invented KPIs, randomly generated charts or a simulated API.

## Three independent projects

| Project | Analytical focus | Modeling focus | Evidence |
|---|---|---|---|
| **Retail Intelligence** | Transaction cleaning, returns and cancellations, revenue patterns, customer behavior and RFM | Standardized/log-transformed customer clustering and separation evaluation | [Project](projects/retail/README.md) · [Dashboard data](public/data/retail.json) |
| **Mobility Forecast** | Seasonal and weekday demand, weather associations, hourly exploration and lag engineering | Chronological next-day forecasting against a seasonal baseline | [Project](projects/mobility/README.md) · [Dashboard data](public/data/mobility.json) |
| **Retention Lab** | Missing charges, contract/tenure patterns, class imbalance and segment churn | Classification, validation-only threshold selection and held-out evaluation | [Project](projects/churn/README.md) · [Dashboard data](public/data/churn.json) |

Source datasets are historical UCI Online Retail, UCI Bike Sharing and IBM's fictional telco customer sample. They are not Kenyan operational data. See [provenance and ethics](docs/DATA_PROVENANCE_AND_ETHICS.md) for original authors, licensing and transferability limitations.

## Explore locally

Prerequisites: Node.js 22+ and npm. Python is **not needed** to view the supplied analysis results.

```sh
npm ci
npm run dev -- --host 127.0.0.1
```

Open the local URL printed by Vite. The website provides three dashboards, chart/table exploration, aggregate exports, model evaluation, data-quality notes, methodology and a public CV download. Exploratory filters do not retrain models or change their held-out scores.

For a production build:

```sh
npm run build
npm run preview -- --host 127.0.0.1
```

The complete static website is in `dist/`. No database, API key, blockchain wallet or paid hosting dependency is required. React was selected because its accessible, responsive presentation suits the task; 3D decoration would not improve these analytical views.

## Reproduce the analyses

Python 3.12 is recommended for broadly available scientific-package wheels. Use an isolated environment:

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/reproduce.py
python -m pytest
```

The delivered retail and mobility runs used explicitly requested, commit-pinned mirrors after the official UCI transfers failed. This is disclosed in each project's README and provenance artifacts. On a fresh machine, use `python scripts/reproduce.py --mirror` to reproduce that transport route; no automatic fresh-source substitution is hidden behind the default command.

Each project includes its own download/cache logic, pipeline, exploratory notebook, tests and documentation. Read the project README for exact execution options and outputs. Network access is needed on the first download. Raw datasets stay in ignored project data folders. Public dashboards contain aggregates and model-evaluation series, never the underlying customer identifiers.

Fixed seeds, dataset fingerprints, split policies and cleaning audits support reproducibility. Small model-score differences may occur across numerical-library versions; the delivery manifest records the environment used for the included results.

## CV and application materials

- `public/cv/Lovender_Kweyu_CV.pdf` — designed public CV; personal phone and referee contacts excluded.
- `artifacts/cv/` — designed and ATS-oriented PDF / editable Word application versions in the complete delivery bundle.
- `artifacts/application/` — supporting application copy and claim-review notes.
- [Interview walkthrough](docs/PORTFOLIO_WALKTHROUGH.md) — questions and limitations to understand before presenting the projects.

KRA experience remains an attachment from **9 May–31 July 2025**. Freelance data analysis is user-confirmed; no client names, dates, employment duration or quantified commercial outcomes have been invented. The new projects are **personal portfolio work**, not KRA assignments or client deployments. Degree coursework is complete; graduation is expected in December 2026. Courses are not represented as completed professional certifications.

## Delivery verification

```sh
python -m pytest
npm run build
python scripts/verify_delivery.py
python scripts/package_delivery.py
```

The shared tests validate dashboard evidence, finite numeric values and public contact privacy. Project tests cover their analytical transformations. `verify_delivery.py` checks PDF extractability/page counts, public-PDF privacy and Word archive integrity, and records file hashes. Website behavioral checks and screenshots are documented in the verification report accompanying delivery.

For browser checks install `requirements-dev.txt` and run `python -m playwright install chromium`. With the local site running, `python scripts/test_website.py` exercises all three actual dashboards at mobile, tablet and desktop widths. `scripts/check_accessibility.py --axe-script /path/to/axe.min.js` supports a separately installed axe-core bundle. Automated accessibility checks supplement rather than replace manual review.

To rebuild the editable CVs, run `npm install --prefix scripts/cv-tools docx`, then `python scripts/generate_cv.py`. Private phone details are read only from the ignored `artifacts/private/contact.json` or the `LOVENDER_PRIVATE_PHONE` environment variable; without either, regenerated documents omit the phone. `--verify-office` additionally requires LibreOffice and checks Word pagination. Windows fonts are used when available, with a bundled ReportLab font fallback on other systems.

## Publish

See [hosting instructions](docs/HOSTING.md) for temporary claimable deployment and GitHub Pages. Suggested repository: `lovendeer/lovender-data-science-portfolio`, containing all three projects and their integrated website. Publication requires account access to `lovendeer`; a profile URL alone does not provide authentication.

Only the public source ZIP is suitable for a public repository. The complete delivery ZIP may contain application CVs with a phone number. Do not upload the complete private bundle to a public host.

## Project structure

```text
src/                    React portfolio and chart components
public/data/            Generated aggregate dashboard JSON
public/cv/              Public-safe downloadable CV
public/portrait.jpg     User-supplied portrait, cropped; metadata stripped
projects/retail/        Retail pipeline, notebook, tests and findings
projects/mobility/      Demand pipeline, notebook, tests and findings
projects/churn/         Churn pipeline, notebook, tests and findings
scripts/                Reproduction, verification, packaging and hosting
tests/                  Cross-project evidence and privacy checks
docs/                   Provenance, hosting and interview guidance
.github/workflows/      Automated verification and GitHub Pages deployment
```

## Attribution and honest use

Analysis and interface developed with AI assistance for this portfolio. The candidate should understand, reproduce and personalize the work before using it to demonstrate proficiency. Dataset rights remain with their respective original sources; no blanket license is asserted over third-party data, the candidate's portrait or personal CV content. This repository is a portfolio demonstration, not a production decision system or a promise of operational model performance.
