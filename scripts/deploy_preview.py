"""Upload only the built public website to Vercel's claimable preview service."""
import json
from pathlib import Path
import tarfile
import requests

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://claude-skills-deploy.vercel.com/api/deploy"


def main():
    site = ROOT / "dist"
    if not (site / "index.html").is_file():
        raise SystemExit("Build the website first: npm run build")
    required = [site / "data" / f"{slug}.json" for slug in ("retail", "mobility", "churn")]
    required += [site / "cv" / "Lovender_Kweyu_CV.pdf", site / "portrait.jpg"]
    for path in required:
        if not path.is_file():
            raise SystemExit(f"Missing required public artifact: {path.relative_to(site)}")
    output = ROOT / "artifacts" / "hosting"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "website.tgz"
    with tarfile.open(archive, "w:gz") as bundle:
        for path in sorted(site.rglob("*")):
            if path.is_file():
                bundle.add(path, arcname=path.relative_to(site).as_posix())
    with archive.open("rb") as stream:
        response = requests.post(ENDPOINT, files={"file": ("website.tgz", stream, "application/gzip")}, data={"framework": "null"}, timeout=180)
    response.raise_for_status()
    result = response.json()
    if "error" in result or not result.get("previewUrl"):
        raise SystemExit(f"Preview service rejected deployment: {result}")
    # Claim links grant ownership. Keep the full response local, never in source control.
    (output / "deployment-private.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
