"""Rebuild all CV/application variants. Run: python scripts/generate_cv.py.

Uses aggregate project evidence from public/data/{retail,mobility,churn}.json.
Never imports fabricated outcomes or treats portfolio work as employment.
DOCX dependency: npm install --prefix scripts/cv-tools docx.
"""
from __future__ import annotations

import json
import math
import argparse
import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

import pymupdf as fitz
from PIL import Image, ImageOps
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/cv"
APP = ROOT / "artifacts/application"
PUBLIC = ROOT / "public/cv"
INK = colors.HexColor("#172C32")
TEAL = colors.HexColor("#17665F")
MUTED = colors.HexColor("#536369")
IVORY = colors.HexColor("#FAF8F2")
PALE = colors.HexColor("#D9E7E1")
W, H = A4


def register_fonts():
    fonts = Path("C:/Windows/Fonts")
    for name, filename in [("Body", "calibri.ttf"), ("BodyBold", "calibrib.ttf"),
                           ("BodyItalic", "calibrii.ttf"), ("Display", "georgia.ttf")]:
        path = fonts / filename
        if not path.exists():
            import reportlab
            bundled = Path(reportlab.__file__).parent / "fonts"
            fallback = {"Body": "Vera.ttf", "BodyBold": "VeraBd.ttf", "BodyItalic": "VeraIt.ttf", "Display": "Vera.ttf"}
            path = bundled / fallback[name]
        pdfmetrics.registerFont(TTFont(name, str(path)))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="BodyBold", italic="BodyItalic")


def evidence():
    found = {}
    for slug in ("retail", "mobility", "churn"):
        path = ROOT / f"public/data/{slug}.json"
        if path.exists():
            found[slug] = json.loads(path.read_text(encoding="utf-8-sig"))
    return found


def measured_sentence(slug, data):
    """Whitelist measured facts; ambiguous units stay out of the CV."""
    models = data.get("models", [])
    if slug == "retail":
        rows = data.get("overview", {}).get("cleanRows")
        if isinstance(rows, (int, float)) and math.isfinite(rows):
            metrics = models[0].get("metrics", {}) if models else {}
            customers, silhouette = metrics.get("customers"), metrics.get("silhouette")
            if customers and isinstance(silhouette, (int, float)) and math.isfinite(silhouette):
                return f"Analysed {int(rows):,} valid purchase rows and {int(customers):,} customers; sampled cluster silhouette {silhouette:.3f} (internal separation, not prediction accuracy)."
            return f"Analysis uses {int(rows):,} cleaned records from a historical retail dataset."
    if slug == "mobility":
        selected_name = data.get("evidence", {}).get("selected_model")
        selected = next((model for model in models if model.get("name") == selected_name), None)
        value = selected.get("metrics", {}).get("MAE") if selected else None
        if isinstance(value, (int, float)) and math.isfinite(value):
            return f"Training-CV-selected {selected_name}: held-out MAE {value:,.1f} rentals/day in rolling next-day evaluation; compared against a weekly seasonal baseline."
        return "Reproducible daily forecasting study with chronological evaluation; results documented in the portfolio."
    preferred = ("mae", "rmse") if slug == "mobility" else ("roc_auc", "rocAuc", "auc")
    candidates = []
    for model in models:
        if slug == "churn" and "frozen test" not in str(model.get("name", "")).lower():
            continue
        for key, value in model.get("metrics", {}).items():
            normalized = key.lower().replace(" ", "_").replace("-", "_")
            if normalized in [p.lower() for p in preferred] and isinstance(value, (int, float)) and math.isfinite(value):
                candidates.append((model, normalized, value))
    if candidates:
        model, key, value = candidates[-1]
        name = str(model.get("name", "Model"))
        if slug == "mobility":
            return f"{name}: {key.upper()} {value:,.1f} in the recorded evaluation; retrospective daily-demand study, not a deployed forecast."
        return f"Frozen test ROC AUC {value:.3f} ({name.replace(' — frozen test', '')}); validation-selected threshold on a fictional dataset."
    return "Reproducible analysis and measured results documented in the accompanying portfolio."


def build_content(data):
    private_file = ROOT / "artifacts/private/contact.json"
    private_contact = json.loads(private_file.read_text(encoding="utf-8")) if private_file.exists() else {}
    phone = os.environ.get("LOVENDER_PRIVATE_PHONE", private_contact.get("phone", ""))
    projects = [
        {"slug": "retail", "title": "Retail customer segmentation", "meta": "UCI Online Retail | Python, pandas, scikit-learn",
         "bullets": ["Prepare transaction data for recency, frequency and monetary (RFM) analysis; explore customer segments, cohort retention and purchasing patterns in interactive React dashboards."]},
        {"slug": "mobility", "title": "Daily bike-demand forecasting", "meta": "UCI Bike Sharing | Python, time-series evaluation",
         "bullets": ["Explore hourly and seasonal demand; engineer lagged and shifted rolling features, and compare Ridge and boosted-tree forecasts using expanding-window cross-validation."]},
        {"slug": "churn", "title": "Telco churn classification", "meta": "IBM fictional telco sample | Python, scikit-learn",
         "bullets": ["Study churn associations and missing charges; compare logistic regression and random forest with train-only preprocessing, stratified splits and validation-only threshold selection."]},
    ]
    for project in projects:
        slug = project["slug"]
        if slug in data:
            project["bullets"][0] = project["bullets"][0].replace("Prepare transaction", "Prepared transaction").replace("explore customer", "explored customer").replace("Explore hourly", "Explored hourly").replace("; engineer ", "; engineered ").replace(", and compare ", ", and compared ").replace("; compare ", "; compared ").replace("Study churn", "Studied churn")
            project["bullets"].append(measured_sentence(slug, data[slug]))
            project["status"] = "Personal portfolio project | 2026"
        else:
            project["status"] = "Personal portfolio project | 2026 | In development"
            project["bullets"].append("In development; no measured performance claim made in this CV.")
    return {
        "name": "LOVENDER HELLEN KWEYU",
        "role": "DATA SCIENCE & ANALYTICS | PYTHON, SQL & ML",
        "location": "Nairobi, Kenya", "email": "lovenderkweyu@gmail.com", "phone": phone,
        "linkedin": "linkedin.com/in/lovender-kweyu", "github": "github.com/lovendeer",
        "summary": "Early-career data science and analytics professional with a quantitative foundation in Mathematics and Computer Science, practical KRA attachment experience and freelance data-analysis work. Combines Python, SQL and statistical exploration with portfolio work in customer segmentation, forecasting and classification. Brings supporting full-stack development skills in React and Node.js. JKUAT coursework complete; graduation expected December 2026.",
        "experience": [
            {"title": "Data Management & Analytics Attachee", "org": "Kenya Revenue Authority (KRA), Nairobi", "date": "9 May - 31 July 2025",
             "detail": "Data Management and Analytics Section | Business Strategy, Technology and Enterprise Modernization Department",
             "bullets": ["Supported collection, cleaning and organisation of datasets for analysis and reporting.", "Validated accuracy and consistency, investigated discrepancies and supported data-quality checks.", "Helped develop and test dashboard visuals; prepared Oracle SQL reports and documented processes to support data governance."]},
            {"title": "Freelance Data Analyst", "org": "Independent engagements", "date": "",
             "bullets": ["Provide data preparation, exploratory analysis and reporting services for independent engagements."]},
        ],
        "education": [
            {"title": "BSc Mathematics and Computer Science", "org": "Jomo Kenyatta University of Agriculture and Technology (JKUAT)", "date": "2022 - 2026",
             "detail": "Coursework complete; graduation expected December 2026.",
             "courses": "Probability and statistics, linear algebra, data structures and algorithms, simulation and modelling, time series and artificial intelligence."},
            {"title": "Kenya Certificate of Secondary Education", "org": "Bunyore Girls High School", "date": "", "detail": "KCSE: B+"},
        ],
        "skills": [
            ["Analysis & statistics", "Python, pandas, NumPy, SciPy; exploratory data analysis, statistical testing; Matplotlib and Seaborn."],
            ["Querying & reporting", "SQL, Oracle, PostgreSQL; data cleaning, validation, reporting and dashboard support."],
            ["Portfolio methods", "scikit-learn; feature engineering, model evaluation, clustering, forecasting and classification."],
            ["Engineering & software", "Git; Docker Compose and ETL practice; Kestra, Terraform and GCP exposure; JavaScript, React, React Native and Node.js."],
        ],
        "projects": projects,
        "earlier": [
            {"title": "Palmer Penguins exploratory analysis", "detail": "Cleaned and joined a 344-record dataset; used SciPy tests and examined a correlation reversal across grouped data.", "url": ""},
            {"title": "Docker data pipeline", "detail": "Personal data-engineering practice using Docker for a reproducible pipeline environment.", "url": ""},
            {"title": "Software projects", "detail": "GPS-based attendance application using React Native, Node.js and geofencing; final-year student communication platform developed as a team project.", "url": ""},
        ],
        "training": [
            ["DataCamp", "Associate Data Scientist in Python track (in progress). Completed coursework in Python, pandas manipulation and joins, statistics, Matplotlib, Seaborn and exploratory data analysis."],
            ["Data Engineering Zoomcamp", "Completed modules covering containerization and workflow orchestration (Docker, Kestra), plus infrastructure as code (Terraform, GCP)."],
        ],
    }


class Page:
    def __init__(self, c, ats=False):
        self.c, self.ats, self.y = c, ats, H - 43
        self.left, self.width = 43, W - 86

    def text(self, text, size=10.4, leading=14.0, color=INK, font="Body", after=5, width=None, x=None):
        style = ParagraphStyle("line", fontName=font, fontSize=size, leading=leading,
                               textColor=color, alignment=TA_LEFT)
        paragraph = Paragraph(text, style)
        width = width or self.width
        _, height = paragraph.wrap(width, H)
        if self.y - height < 43:
            raise RuntimeError(f"CV page overflow: {text[:80]} at {self.y:.1f}")
        paragraph.drawOn(self.c, self.left if x is None else x, self.y - height)
        self.y -= height + after

    def bullet(self, text):
        self.text("- " + escape(text), after=3)

    def heading(self, title):
        self.y -= 7
        self.text(title.upper(), size=10, leading=13, color=TEAL if not self.ats else INK, font="BodyBold", after=8)

    def entry(self, title, meta, date=""):
        self.text(escape(title), size=12, leading=15, font="BodyBold", after=1)
        self.text(escape(meta + (" | " + date if date else "")), size=9.6, leading=12.3, color=MUTED, after=5)


def backdrop(c, number, ats):
    if not ats:
        c.setFillColor(IVORY)
        c.rect(0, 0, W, H, fill=1, stroke=0)
        c.setFillColor(TEAL)
        c.rect(0, H-7, W, 7, fill=1, stroke=0)
    c.setStrokeColor(PALE if not ats else colors.HexColor("#BBBBBB"))
    c.line(43, 34, W-43, 34)
    c.setFont("Body", 8)
    c.setFillColor(MUTED)
    c.drawString(43, 21, "LOVENDER HELLEN KWEYU  |  DATA SCIENCE & ANALYTICS")
    c.drawRightString(W-43, 21, f"{number} / 2")


def header(page, content, private):
    c = page.c
    if not page.ats:
        portrait = ROOT / "public/portrait.jpg"
        if portrait.exists():
            image = ImageOps.fit(Image.open(portrait).convert("RGB"), (420, 500), centering=(0.5, 0.4))
            cropped = OUT / "portrait-cv.jpg"
            image.save(cropped, quality=95)
            c.drawImage(str(cropped), W-151, H-174, 108, 129, mask="auto")
        name_width = page.width - 123
        page.text("LOVENDER HELLEN<br/>KWEYU", size=25, leading=29, font="Display", after=10, width=name_width)
    else:
        page.text(content["name"], size=22, leading=26, font="BodyBold", after=7)
    page.text(escape(content["role"]), size=10.6, leading=14, font="BodyBold", color=TEAL if not page.ats else INK, after=8)
    width = page.width if page.ats else page.width-123
    page.text("Nairobi, Kenya" + (" | " + content["phone"] if private else ""), size=9.6, leading=12.5, after=2, width=width)
    page.text(f'<link href="mailto:{content["email"]}">{content["email"]}</link>', size=9.6, leading=12.5, after=2, width=width)
    page.text(f'<link href="https://{content["linkedin"]}">{content["linkedin"]}</link>', size=9.6, leading=12.5, after=2, width=width)
    page.text(f'<link href="https://{content["github"]}">{content["github"]}</link>', size=9.6, leading=12.5, after=2, width=width)
    page.y = min(page.y-6, H-194 if not page.ats else page.y-6)


def make_pdf(path, content, private=True, ats=False):
    c = canvas.Canvas(str(path), pagesize=A4, pageCompression=1)
    c.setTitle("Lovender Hellen Kweyu | Data Science and Analytics CV" + (" | ATS" if ats else ""))
    c.setAuthor("Lovender Hellen Kweyu")
    backdrop(c, 1, ats)
    p = Page(c, ats)
    header(p, content, private)
    p.heading("Profile")
    p.text(escape(content["summary"]), after=4)
    p.heading("Experience")
    for job in content["experience"]:
        p.entry(job["title"], job["org"], job["date"])
        if job.get("detail"):
            p.text(escape(job["detail"]), size=9.1, leading=11.8, color=MUTED, after=5)
        for bullet in job["bullets"]:
            p.bullet(bullet)
        p.y -= 4
    p.heading("Education")
    for item in content["education"]:
        p.entry(item["title"], item["org"], item["date"])
        p.text(escape(item["detail"]), after=4)
        if item.get("courses"):
            p.text("Relevant coursework: " + escape(item["courses"]), size=9.7, leading=12.5, after=7)
    p.heading("Technical skills")
    for label, value in content["skills"]:
        p.text(f"<b>{escape(label)}</b> — {escape(value)}", size=9.7, leading=12.7, after=4)
    c.showPage()
    backdrop(c, 2, ats)
    p = Page(c, ats)
    p.text("Selected analysis & projects", size=23, leading=28, font="Display" if not ats else "BodyBold", after=10)
    p.heading("Personal portfolio projects | 2026")
    for project in content["projects"]:
        p.entry(project["title"], project["meta"])
        if "In development" in project["status"]:
            p.text("In development", size=9, leading=11, color=MUTED, after=2)
        for bullet in project["bullets"]:
            p.bullet(bullet)
        p.y -= 4
    p.heading("Additional projects")
    for project in content["earlier"]:
        title = escape(project["title"])
        if project["url"]:
            title = f'<link href="{project["url"]}">{title}</link>'
        p.text(f"<b>{title}.</b> {escape(project['detail'])}", size=9.7, leading=12.7, after=5)
    p.heading("Professional development")
    for label, text in content["training"]:
        p.text(f"<b>{escape(label)}.</b> {escape(text)}", size=9.5, leading=12.5, after=5)
    c.save()


def make_cover_pdf(path, blocks):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle("Lovender Hellen Kweyu | Adaptable cover letter")
    c.setAuthor("Lovender Hellen Kweyu")
    p = Page(c)
    p.text("Lovender Hellen Kweyu", size=23, leading=29, font="Display", after=8)
    contact = build_content({})
    p.text("Nairobi, Kenya | lovenderkweyu@gmail.com" + (" | " + contact["phone"] if contact["phone"] else ""), size=10, after=20)
    for text in blocks:
        p.text(escape(text), size=11, leading=16, after=13)
    c.save()


def verify_and_render():
    checks = []
    for file in sorted(OUT.glob("*.pdf")):
        doc = fitz.open(file)
        text = "\n".join(page.get_text() for page in doc)
        assert len(doc) == 2, (file.name, len(doc))
        assert "LOVENDER" in text and "December 2026" in text
        assert "Freelance Data Analyst" in text
        if "Public" in file.name:
            assert "+254" not in text
        if "ATS" in file.name:
            assert all(not page.get_images() for page in doc)
        checks.append({"file": str(file.relative_to(ROOT)), "pages": len(doc), "characters": len(text),
                       "images_per_page": [len(page.get_images()) for page in doc]})
        (OUT / (file.stem+".txt")).write_text(text, encoding="utf-8")
        if file.name == "Lovender_Hellen_Kweyu_CV.pdf":
            for i, page in enumerate(doc):
                page.get_pixmap(matrix=fitz.Matrix(1.4, 1.4)).save(OUT / f"preview-page-{i+1}.png")
    (OUT / "verification.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    word_checks = []
    for file in sorted(OUT.glob("*.docx")):
        with zipfile.ZipFile(file) as archive:
            assert archive.testzip() is None
            for member in archive.namelist():
                if member.endswith((".xml", ".rels")):
                    ElementTree.fromstring(archive.read(member))
            xml = ElementTree.fromstring(archive.read("word/document.xml"))
            text = " ".join(node.text or "" for node in xml.findall(".//w:t", namespace))
            assert "Freelance Data Analyst" in text and "December 2026" in text
            images = [member for member in archive.namelist() if member.startswith("word/media/")]
            tables = xml.findall(".//w:tbl", namespace)
            if "Public" in file.name:
                assert "+254" not in text
            if "ATS" in file.name:
                assert not images and not tables
            word_checks.append({"file": file.name, "archive_valid": True, "xml_valid": True,
                                "images": len(images), "tables": len(tables), "text_characters": len(text)})
    (OUT / "word-verification.json").write_text(json.dumps(word_checks, indent=2), encoding="utf-8")
    with fitz.open(APP / "Lovender_Kweyu_Cover_Letter_Template.pdf") as letter:
        assert len(letter) == 1
        letter[0].get_pixmap(matrix=fitz.Matrix(1.2, 1.2)).save(APP / "cover-letter-preview.png")
    return checks


def verify_office():
    soffice = Path("C:/Program Files/LibreOffice/program/soffice.com")
    if not soffice.exists():
        raise RuntimeError("LibreOffice is unavailable; cannot verify Word pagination.")
    destination = OUT / "word-render"
    destination.mkdir(exist_ok=True)
    files = list(OUT.glob("*.docx")) + [APP / "Lovender_Kweyu_Cover_Letter_Template.docx"]
    subprocess.run([str(soffice), "-env:UserInstallation=file:///C:/Users/USER/AppData/Local/Temp/opencode/cv-office-profile", "--headless", "--convert-to", "pdf", "--outdir", str(destination), *map(str, files)], check=True)
    checks = []
    for file in files:
        pdf = destination / (file.stem + ".pdf")
        with fitz.open(pdf) as doc:
            expected_pages = 1 if "Cover_Letter" in file.name else 2
            assert len(doc) == expected_pages, (file.name, len(doc))
            # LibreOffice shares image resources between pages; count painted
            # image occurrences, not resources merely present in the page tree.
            images = [len(page.get_image_info()) for page in doc]
            if "ATS" in file.name:
                assert images == [0, 0]
            elif "CV" in file.name:
                assert images == [1, 0]
            if "Public" in file.name:
                assert "+254" not in "".join(page.get_text() for page in doc)
            for i, page in enumerate(doc):
                page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2)).save(destination / f"{file.stem}-page-{i+1}.png")
            checks.append({"docx": file.name, "rendered_pages": len(doc), "images_per_page": images})
    (OUT / "office-verification.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-office", action="store_true", help="Render all DOCX files with LibreOffice and assert pagination.")
    args = parser.parse_args()
    for folder in (OUT, APP, PUBLIC):
        folder.mkdir(parents=True, exist_ok=True)
    register_fonts()
    data = evidence()
    content = build_content(data)
    (OUT / "content.json").write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    variants = [
        ("Lovender_Hellen_Kweyu_CV", True, False),
        ("Lovender_Hellen_Kweyu_CV_Public", False, False),
        ("Lovender_Hellen_Kweyu_ATS", True, True),
        ("Lovender_Hellen_Kweyu_ATS_Public", False, True),
    ]
    for name, private, ats in variants:
        make_pdf(OUT / (name+".pdf"), content, private, ats)
    blocks = ["[Date]", "Hiring Manager | [Organisation]", "Re: [Role title and reference]", "Dear [Hiring Manager / Recruitment Team],",
              "I am applying for the [role title] position at [organisation]. With Mathematics and Computer Science coursework completed at JKUAT and graduation expected in December 2026, I bring a quantitative foundation and practical experience in data preparation, validation and reporting.",
              "During my May-July 2025 attachment in KRA's Data Management and Analytics Section, I supported data-quality checks, Oracle SQL reporting, dashboard visuals and process documentation. My independent freelance analysis work also involves data preparation, exploratory analysis and reporting.",
              "My personal portfolio includes statistical exploration and reproducible Python workflows. [Choose one completed project relevant to this role; describe its verified method or result and add the project link.] I am particularly interested in [specific team problem or responsibility from the vacancy] and would welcome the opportunity to contribute careful analysis and clear communication.",
              "I have attached my CV and would be glad to discuss how my skills align with your team's needs. Thank you for considering my application.", "Yours sincerely,", "Lovender Hellen Kweyu"]
    (APP / "cover-letter-content.json").write_text(json.dumps(blocks, indent=2), encoding="utf-8")
    make_cover_pdf(APP / "Lovender_Kweyu_Cover_Letter_Template.pdf", blocks)
    subprocess.run(["node", str(ROOT / "scripts/generate_cv_docx.cjs")], cwd=ROOT, check=True)
    public_map = {"Lovender_Hellen_Kweyu_CV_Public": "lovender-kweyu-cv", "Lovender_Hellen_Kweyu_ATS_Public": "lovender-kweyu-ats"}
    for source, target in public_map.items():
        for ext in ("pdf", "docx"):
            shutil.copy2(OUT / f"{source}.{ext}", PUBLIC / f"{target}.{ext}")
    # Case-sensitive canonical names used by the frontend/root contract.
    # Always source public-safe variants, never the private application files.
    for ext in ("pdf", "docx"):
        shutil.copy2(OUT / f"Lovender_Hellen_Kweyu_CV_Public.{ext}",
                     PUBLIC / f"Lovender_Kweyu_CV.{ext}")
    # Never publish content.json: it intentionally contains the private phone number.
    checks = verify_and_render()
    if args.verify_office:
        verify_office()
    (OUT / "evidence-used.json").write_text(json.dumps({slug: {"generatedAt": value.get("generatedAt"), "overview": value.get("overview"), "models": value.get("models")} for slug, value in data.items()}, indent=2), encoding="utf-8")
    print(json.dumps({"project_evidence_loaded": list(data), "pdf_checks": checks}, indent=2))


if __name__ == "__main__":
    main()
