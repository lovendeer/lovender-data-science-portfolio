"""Rebuild all three evidence files without coupling their implementations."""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mirror", action="store_true", help="Explicitly use the documented commit-pinned UCI mirrors for retail and mobility")
    parser.add_argument("projects", nargs="*", choices=["retail", "mobility", "churn"])
    args = parser.parse_args()
    for slug in args.projects or ["retail", "mobility", "churn"]:
        project = ROOT / "projects" / slug
        candidates = [project / "pipeline.py", project / "analysis.py"]
        entry = next((path for path in candidates if path.exists()), None)
        if entry is None:
            raise SystemExit(f"No pipeline entrypoint for {slug}; consult its README.")
        print(f"Rebuilding {slug} with {entry.relative_to(ROOT)}", flush=True)
        command = [sys.executable, str(entry)]
        if args.mirror and slug in ("retail", "mobility"):
            command.append("--mirror")
        subprocess.run(command, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
