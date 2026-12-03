"""Validate portable artifacts and write a machine-readable delivery manifest."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import re
from pathlib import Path
import zipfile

import pymupdf

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(path):
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    result = {"verifiedAt": datetime.now(timezone.utc).isoformat(), "projects": [], "documents": [], "runtime": {}}
    for package in ["pandas", "numpy", "scikit-learn", "scipy", "reportlab", "python-docx"]:
        result["runtime"][package] = importlib.metadata.version(package)
    for slug in ("retail", "mobility", "churn"):
        path = ROOT / "public" / "data" / f"{slug}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["charts"] and data["models"]
        result["projects"].append({**fingerprint(path), "rows": data["overview"]["rows"], "cleanRows": data["overview"]["cleanRows"], "models": data["models"]})
    documents = list((ROOT / "artifacts" / "cv").glob("*.pdf")) + list((ROOT / "public" / "cv").glob("*.pdf"))
    assert documents, "No PDF CV generated"
    for path in documents:
        with pymupdf.open(path) as pdf:
            texts = [page.get_text() for page in pdf]
            text = "\n".join(texts)
            assert "LOVENDER" in text.upper(), f"Candidate name missing: {path}"
            assert all(len(page.strip()) > 100 for page in texts), f"Blank page: {path}"
            assert len(pdf) <= 3, f"CV unexpectedly long: {path}"
            if "public" in path.parts:
                compact = "".join(text.split())
                assert not re.search(r"(?:\+?254|0)[71]\d{8}", compact), f"Phone number in public PDF: {path}"
                emails = re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
                assert set(emails) <= {"lovenderkweyu@gmail.com"}, f"Unexpected email in public PDF: {path}"
            result["documents"].append({**fingerprint(path), "pages": len(pdf), "extractableCharacters": len(text)})
    for path in (ROOT / "artifacts" / "cv").glob("*.docx"):
        with zipfile.ZipFile(path) as doc:
            assert doc.testzip() is None
            assert "word/document.xml" in doc.namelist()
        result["documents"].append(fingerprint(path))
    output = ROOT / "artifacts" / "verification"
    output.mkdir(parents=True, exist_ok=True)
    (output / "manifest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"projects": len(result["projects"]), "documents": len(result["documents"]), "manifest": str(output / "manifest.json")}, indent=2))


if __name__ == "__main__":
    main()
