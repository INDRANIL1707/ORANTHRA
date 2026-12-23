#!/usr/bin/env python3
"""Fail-fast live OpenUSD integration verifier; missing pxr is a failure, not a skip."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import sys
from datetime import datetime, timezone


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",type=Path,default=Path("tests/fixtures/spatial_scene_minimal_v1.usda"))
    parser.add_argument("--output",type=Path,default=Path("artifacts/spatial_validation/openusd_result.json"))
    args=parser.parse_args()
    started=datetime.now(timezone.utc).isoformat()
    try:
        import pxr
        from pxr import Usd
        from oranthra.spatial_sdk import OpenUSDSceneAdapter, UpAxis
    except Exception as exc:
        report={"schema_version":"1.0","status":"FAIL_MISSING_OPENUSD","created_utc":started,
                "python":sys.version.split()[0],"platform":platform.platform(),"error":repr(exc),
                "action":"Install usd-core in Python >=3.10, then rerun this verifier; do not treat pytest skip as pass."}
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
        print(json.dumps(report,indent=2,sort_keys=True))
        return 2
    fixture=args.fixture.resolve()
    stage=Usd.Stage.Open(str(fixture))
    if stage is None:
        raise RuntimeError("OpenUSD failed to open fixture: "+str(fixture))
    snap=OpenUSDSceneAdapter.from_stage(
        stage,scene_id="ORANTHRA-USD-LIVE-v1",source_ref="fixture:"+fixture.name,
        captured_at_ns=1_000_000,timestamp_uncertainty_ns=100,
        attribute_allowlist=("semantic:label",)
    )
    world=snap.world_transform("/World/Chair")
    metric=snap.world_transform_meters("/World/Chair")
    expected_world=(1.1,2.2,3.3)
    expected_metric=(0.011,0.022,0.033)
    actual_world=(world[0][3],world[1][3],world[2][3])
    actual_metric=(metric[0][3],metric[1][3],metric[2][3])
    tolerance=1e-6
    if snap.up_axis is not UpAxis.Z: raise AssertionError("fixture up-axis did not round-trip as Z")
    if abs(snap.meters_per_unit-0.01)>1e-12: raise AssertionError("metersPerUnit did not round-trip")
    if set(node.path for node in snap.nodes)!={"/World","/World/Chair"}: raise AssertionError("unexpected scene node paths")
    if not all(abs(a-e)<tolerance for a,e in zip(actual_world,expected_world)): raise AssertionError("world transform mismatch: "+repr(actual_world))
    if not all(abs(a-e)<tolerance for a,e in zip(actual_metric,expected_metric)): raise AssertionError("metre transform mismatch: "+repr(actual_metric))
    chair=next(node for node in snap.nodes if node.path=="/World/Chair")
    if chair.attributes.get("semantic:label")!="chair": raise AssertionError("allowlisted semantic attribute missing")
    report={
        "schema_version":"1.0","status":"PASS","evidence_class":"live OpenUSD pxr integration",
        "created_utc":started,"python":sys.version.split()[0],"platform":platform.platform(),
        "pxr_module":getattr(pxr,"__file__",None),"usd_version":getattr(Usd,"GetVersion",lambda:None)(),
        "fixture":str(fixture),"fixture_sha256":__import__("hashlib").sha256(fixture.read_bytes()).hexdigest(),
        "scene_node_count":len(snap.nodes),"up_axis":snap.up_axis.value,"meters_per_unit":snap.meters_per_unit,
        "world_translation_stage_units":actual_world,"world_translation_meters":actual_metric,
        "expected_world_translation_stage_units":expected_world,"expected_world_translation_meters":expected_metric,
        "matrix_convention":"column-vector-local-to-parent","attribute_allowlist":["semantic:label"],
        "assertions":{"open_stage":True,"axis_and_units":True,"stage_transform":True,"metre_conversion":True,"attribute_allowlist":True}
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
