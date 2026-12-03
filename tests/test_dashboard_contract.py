"""Guard the shared static-dashboard evidence and public privacy boundary."""
import json
import math
import re
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ["retail", "mobility", "churn"]


def finite_tree(value):
    if isinstance(value, float):
        assert math.isfinite(value)
    elif isinstance(value, dict):
        for item in value.values():
            finite_tree(item)
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)


@pytest.mark.parametrize("slug", SLUGS)
def test_dashboard_contract(slug):
    path = ROOT / "public" / "data" / f"{slug}.json"
    assert path.exists(), f"Run the {slug} pipeline first"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["slug"] == slug
    for key in ["title", "subtitle", "source", "overview", "kpis", "quality", "insights", "charts", "models", "methodology", "limitations"]:
        assert data[key], f"{slug} missing evidence: {key}"
    assert data["source"]["url"].startswith("https://")
    assert 0 < data["overview"]["cleanRows"] <= data["overview"]["rows"]
    assert len(data["charts"]) >= 3
    finite_tree(data)
    for chart in data["charts"]:
        assert chart["type"] in ("bar", "line", "scatter")
        assert chart["data"], chart["id"]
        assert all(chart["xKey"] in row and chart["yKey"] in row for row in chart["data"])
    for model in data["models"]:
        assert model["metrics"], model["name"]
        assert all(isinstance(value, (int, float)) for value in model["metrics"].values())


def test_public_website_excludes_private_contacts():
    for folder in [ROOT / "src", ROOT / "public" / "data"]:
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix in (".json", ".js", ".jsx", ".ts", ".tsx", ".html"):
                text = path.read_text(encoding="utf-8").replace(" ", "")
                assert not re.search(r"(?<![\d.])(?:\+?254|0)[71]\d{8}(?!\d)", text), str(path)
