import json
from pathlib import Path

def run_notebook(path):
    nb=json.loads(Path(path).read_text(encoding="utf-8"))
    scope={}
    for i,cell in enumerate(nb["cells"]):
        if cell["cell_type"]=="code":
            exec(compile("".join(cell["source"]),f"{path}:cell{i}","exec"),scope)

def test_rhwcc_notebook_executes():
    run_notebook("notebooks/11_rhwcc_interaction_compiler_smoke.ipynb")

def test_catalog_notebook_executes():
    run_notebook("notebooks/12_dataset_registry_audit.ipynb")

def test_v020_json_schemas_and_catalog_parse():
    catalog=json.loads(Path("datasets/catalog_v0.20.json").read_text(encoding="utf-8"))
    assert catalog["catalog_version"]=="0.20.0"
    assert len({x["id"] for x in catalog["datasets"]})==len(catalog["datasets"])
    for path in ("schemas/coupling_evidence_v1.schema.json","schemas/coupling_hypothesis_v1.schema.json","schemas/task_capsule_v1.schema.json","schemas/somatic_signal_block_v1.schema.json"):
        schema=json.loads(Path(path).read_text(encoding="utf-8"))
        assert schema["$schema"].endswith("2020-12/schema")
