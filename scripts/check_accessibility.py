"""Run axe on real pages. Install axe-core separately and pass its axe.min.js path."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--axe-script", required=True, type=Path)
    parser.add_argument("--url", default="http://localhost:5173/")
    args = parser.parse_args()
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(reduced_motion="reduce")
        for width in (1440, 390):
            page.set_viewport_size({"width": width, "height": 1000})
            for fragment in ("overview", "retail", "mobility", "churn", "about"):
                page.goto(args.url.rstrip("/") + "/#" + fragment, wait_until="networkidle")
                page.add_script_tag(path=str(args.axe_script))
                report = page.evaluate("async () => await axe.run(document, {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})")
                results.append({"page": fragment, "width": width,
                                "violations": [{"id": v["id"], "impact": v["impact"], "description": v["description"],
                                                "nodes": [{"target": n["target"], "summary": n.get("failureSummary")} for n in v["nodes"]]} for v in report["violations"]]})
        browser.close()
    output = Path(__file__).resolve().parents[1] / "artifacts/verification/accessibility.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps([{ "page": row["page"], "width": row["width"],
                        "violations": [{"id": violation["id"], "nodes": len(violation["nodes"])} for violation in row["violations"]]}
                      for row in results], indent=2))
    raise SystemExit(1 if any(row["violations"] for row in results) else 0)


if __name__ == "__main__":
    main()
