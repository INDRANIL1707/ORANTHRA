import json
from pathlib import Path


def test_sie_ois_smoke_notebook_executes_all_code_cells():
    root = Path.cwd()
    notebook_path = root / "notebooks" / "06_sie_ois_spatial_smoke.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    namespace = {}
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            source = "".join(cell["source"])
            exec(compile(source, f"{notebook_path.name}:cell-{index}", "exec"), namespace)
