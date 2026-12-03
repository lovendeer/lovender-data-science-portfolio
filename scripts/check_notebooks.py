"""Check retained notebook execution evidence and summarize narrative coverage."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for path in sorted((root / "projects").glob("*/analysis.ipynb")):
    notebook = json.loads(path.read_text(encoding="utf-8"))
    code = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    errors = [item for cell in code for item in cell.get("outputs", []) if item.get("output_type") == "error"]
    print(json.dumps({"project": path.parent.name, "codeCells": len(code),
                      "executed": [cell["execution_count"] for cell in code],
                      "errors": [item.get("ename") for item in errors],
                      "firstCell": "".join(code[0]["source"])}))
    assert code and not errors
    assert all(cell.get("execution_count") is not None for cell in code), f"Unexecuted cells in {path}"
