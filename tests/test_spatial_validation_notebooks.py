from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
NOTEBOOKS = (
    ROOT / "notebooks" / "ORANTHRA_SDK_OpenUSD_Validation_v0.24.ipynb",
    ROOT / "notebooks" / "ORANTHRA_Native_SLAM_KITTI_Benchmark_v0.24.ipynb",
    ROOT / "notebooks" / "ORANTHRA_EuRoC_VIO_Benchmark_v0.25.ipynb",
)


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda path: path.name)
def test_validation_notebook_is_valid_json_and_python_cells_parse(path: Path) -> None:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    assert notebook["nbformat_minor"] >= 4
    assert notebook["metadata"]["kernelspec"]["name"] == "python3"
    assert notebook["cells"]
    code_cells = 0
    for index, cell in enumerate(notebook["cells"]):
        source = cell["source"]
        source_text = "".join(source) if isinstance(source, list) else source
        if cell["cell_type"] != "code":
            continue
        code_cells += 1
        try:
            ast.parse(source_text, filename=f"{path.name}:cell-{index}")
        except SyntaxError as exc:
            pytest.fail(f"{path.name} cell {index} has invalid Python: {exc}")
    assert code_cells >= 5


def test_notebooks_keep_native_and_sdk_compute_environments_separate() -> None:
    sdk = NOTEBOOKS[0].read_text(encoding="utf-8")
    native = NOTEBOOKS[1].read_text(encoding="utf-8")
    euroc = NOTEBOOKS[2].read_text(encoding="utf-8")
    assert "verify_openusd.py" in sdk
    assert "run_sdk_validation.sh" in sdk
    assert "docker" in native.lower()
    assert "run_native_kitti.py" in native
    assert "KITTI_ROOT" in native
    assert "native_slam_executed" in sdk or "native_slam" in sdk.lower()
    assert "run_native_euroc.py" in euroc
    assert "EUROC_SEQUENCE_ROOT" in euroc
    assert "evaluate_native_euroc.py" in euroc
