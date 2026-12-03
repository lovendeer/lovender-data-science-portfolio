"""Exercise the integrated website with the actual three published analyses."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:5173/")
    args = parser.parse_args()
    url = args.url.rstrip("/") + "/"
    output = ROOT / "artifacts" / "verification"
    output.mkdir(parents=True, exist_ok=True)
    checks = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url, wait_until="networkidle")
        expect(page.locator(".hero h1")).to_contain_text("perspective")
        assert page.locator(".portrait img").evaluate("image => image.complete && image.naturalWidth > 0")
        page.screenshot(path=str(output / "portfolio-desktop.png"), full_page=True)
        for slug in ("retail", "mobility", "churn"):
            data = json.loads((ROOT / "public" / "data" / f"{slug}.json").read_text(encoding="utf-8"))
            page.goto(url + "#" + slug, wait_until="networkidle")
            expect(page.locator(".kpi-card")).to_have_count(len(data["kpis"]))
            assert page.locator(".chart-panel").count() == len(data["charts"])
            assert page.locator(".recharts-surface").count() > 0
            original_models = page.locator(".model-table").inner_text()
            original_kpis = page.locator(".kpi-grid").inner_text()
            chart = page.locator(".chart-panel").first
            chart.get_by_role("button", name="Data table", exact=True).click()
            expect(chart.locator("tbody tr")).to_have_count(len(data["charts"][0]["data"]))
            chart.get_by_role("button", name="Filter " + data["charts"][0]["title"], exact=True).click()
            chart.get_by_label("Category / x value").select_option(index=1)
            xkey = data["charts"][0]["xKey"]
            first_x = data["charts"][0]["data"][0][xkey]
            expected_rows = sum(row[xkey] == first_x for row in data["charts"][0]["data"])
            expect(chart.locator("tbody tr")).to_have_count(expected_rows)
            with page.expect_download() as download:
                chart.get_by_role("button", name="CSV", exact=True).click()
            assert download.value.suggested_filename.endswith(".csv")
            assert page.locator(".model-table").inner_text() == original_models
            assert page.locator(".kpi-grid").inner_text() == original_kpis
            chart.get_by_role("button", name="Reset filters", exact=True).click()
            expect(chart.locator("tbody tr")).to_have_count(len(data["charts"][0]["data"]))
            with page.expect_download() as download:
                page.get_by_role("button", name="Download findings", exact=True).click()
            target = output / download.value.suggested_filename
            download.value.save_as(target)
            assert json.loads(target.read_text(encoding="utf-8"))["slug"] == slug
            page.get_by_role("button", name="Data & source", exact=True).click()
            expect(page.locator(".source-info")).to_contain_text(data["source"]["name"])
            page.get_by_role("button", name="Limitations", exact=True).click()
            assert page.locator(".limitations li").count() == len(data["limitations"])
            page.get_by_role("button", name="Methodology", exact=True).click()
            page.screenshot(path=str(output / f"{slug}-desktop.png"), full_page=True)
            for width in (390, 768, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow: {slug} at {width}"
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(output / f"{slug}-mobile.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 1000})
            checks.append({"project": slug, "kpis": len(data["kpis"]), "charts": len(data["charts"]), "filters": "passed", "downloads": "passed", "fixed_model_scores": "passed"})
        public_cv = page.request.get(url + "cv/Lovender_Kweyu_CV.pdf")
        assert public_cv.ok and public_cv.body().startswith(b"%PDF"), "Broken public CV download"
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(url, wait_until="networkidle")
        page.get_by_role("button", name="Open navigation", exact=True).click()
        page.get_by_role("link", name="About me", exact=True).click()
        expect(page.locator(".timeline")).to_contain_text("DECEMBER 2026")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(output / "about-mobile.png"), full_page=True)
        assert not errors, errors
        browser.close()
    report = {"url": url, "status": "PASS", "projects": checks, "runtimeErrors": errors, "viewports": [390, 768, 1440], "publicCv": "PDF download passed", "note": "Behavioral checks, not a claim of full WCAG or cross-browser certification."}
    (output / "website-tests.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
