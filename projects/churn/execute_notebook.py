"""Execute the narrative notebook without requiring the Jupyter command on PATH."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    path = root / "analysis.ipynb"
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(notebook, timeout=180, kernel_name="python3",
                   resources={"metadata": {"path": str(root)}}).execute()
    nbformat.write(notebook, path)
    print(f"Executed and saved {len(notebook.cells)} cells: {path}")
