"""Produce a public-safe source archive and a private application deliverable bundle."""
from pathlib import Path
import csv
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".git", "data", ".cache", ".venv", ".ipynb_checkpoints"}
SOURCE_DIRS = ["src", "public", "projects", "scripts", "tests", "docs", ".github"]
SOURCE_FILES = ["README.md", "DELIVERY_PLAN.md", ".gitignore", "package.json", "package-lock.json", "vite.config.js", "vite.config.ts", "index.html", "requirements.txt", "requirements-dev.txt", "pytest.ini"]


def is_raw_dataset(path):
    if path.suffix.lower() in {".xlsx", ".xls", ".parquet", ".feather", ".sqlite", ".db"}:
        return True
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig") as stream:
            columns = {column.strip().lower() for column in next(csv.reader(stream), [])}
        if columns & {"customerid", "invoiceno", "stockcode"}:
            return True
    return False


def source_files():
    for name in SOURCE_FILES:
        path = ROOT / name
        if path.is_file():
            yield path
    for name in SOURCE_DIRS:
        directory = ROOT / name
        for path in directory.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(directory)
            # Aggregate public/data is required; only project-level raw data is excluded.
            denied = SKIP_DIRS - {"data"} if name == "public" else SKIP_DIRS
            if any(part in denied for part in relative.parts):
                continue
            if path.suffix in {".pyc", ".joblib", ".pkl", ".tgz", ".zip"} or path.name.startswith(".env"):
                continue
            if path.name.startswith(".coverage"):
                continue
            if is_raw_dataset(path):
                continue
            yield path


def write_zip(target, files):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            archive.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert "public/data/retail.json" in archive.namelist()
        assert not any("node_modules/" in name or "/data/raw" in name for name in archive.namelist())
    print(f"{target.name}: {target.stat().st_size:,} bytes")


def main():
    output = ROOT / "artifacts" / "delivery"
    output.mkdir(parents=True, exist_ok=True)
    source = list(source_files())
    write_zip(output / "Lovender_Portfolio_Public_Source.zip", source)
    private_materials = []
    for folder in ["cv", "application", "verification"]:
        for path in (ROOT / "artifacts" / folder).rglob("*"):
            if path.is_file() and path.suffix not in (".png", ".jpg"):
                private_materials.append(path)
    built_site = [path for path in (ROOT / "dist").rglob("*") if path.is_file()]
    write_zip(output / "Lovender_Complete_Delivery.zip", source + private_materials + built_site)
    with zipfile.ZipFile(output / "Lovender_Website_Static.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in built_site:
            archive.write(path, path.relative_to(ROOT / "dist").as_posix())
    print("Lovender_Website_Static.zip: ready for a static host; public files only")


if __name__ == "__main__":
    main()
