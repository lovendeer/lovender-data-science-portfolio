"""Public source must exclude raw datasets even in a custom cache directory."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_delivery", ROOT / "scripts/package_delivery.py")
packaging = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packaging)


def test_cache_and_custom_raw_files_are_excluded(tmp_path, monkeypatch):
    for relative in ["projects/churn/.cache/churn/raw.csv", "projects/retail/data/raw/source.xlsx",
                     "projects/churn/custom-location/source.csv", "projects/mobility/custom/source.xlsx"]:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("customerID,Churn\nfixture-only,No\n", encoding="utf-8")
    aggregate = tmp_path / "projects/churn/outputs/test_risk_buckets.csv"
    aggregate.parent.mkdir(parents=True, exist_ok=True)
    aggregate.write_text("band,customers\nlow,10\n", encoding="utf-8")
    dashboard = tmp_path / "public/data/churn.json"
    dashboard.parent.mkdir(parents=True, exist_ok=True)
    dashboard.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(packaging, "ROOT", tmp_path)
    members = {path.relative_to(tmp_path).as_posix() for path in packaging.source_files()}
    assert members == {"projects/churn/outputs/test_risk_buckets.csv", "public/data/churn.json"}


def test_public_source_contains_no_source_customer_ids():
    import re
    for path in packaging.source_files():
        if path.suffix in (".py", ".md", ".json", ".csv", ".ipynb", ".js", ".jsx", ".txt"):
            payload = path.read_bytes()
            encoding = "utf-16" if payload.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
            text = payload.decode(encoding)
            assert not re.search(r"\b\d{4}-[A-Z]{5}\b", text), str(path)
