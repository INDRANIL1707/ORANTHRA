import json
from pathlib import Path


def test_iipe_nira_smoke_notebook_executes_all_code_cells():
    root = Path.cwd()
    notebook_path = root / "notebooks" / "08_iipe_nira_evaluation_smoke.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    namespace = {}
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            code = "".join(cell["source"])
            exec(compile(code, f"{notebook_path.name}:cell-{index}", "exec"), namespace)
