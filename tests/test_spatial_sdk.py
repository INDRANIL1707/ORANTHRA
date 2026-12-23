from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from oranthra.spatial_sdk import (
    Handedness,
    OpenUSDSceneAdapter,
    ORBSLAM3Adapter,
    ScaleStatus,
    SceneNode,
    SceneSnapshot,
    UpAxis,
    VINSFusionAdapter,
)

IDENTITY4 = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
ZERO6 = tuple(tuple(0.0 for _ in range(6)) for _ in range(6))


def sample_pose(provider_id: str = "orb_slam3") -> dict:
    return {
        "provider_id": provider_id,
        "timestamp_ns": 100,
        "timestamp_uncertainty_ns": 50,
        "world_frame": "world",
        "body_frame": "camera",
        "position_m": [1.0, 2.0, 3.0],
        "orientation_xyzw": [0.0, 0.0, 0.0, 1.0],
        "covariance_6x6": [list(row) for row in ZERO6],
        "tracking_state": "tracking",
        "scale_status": "metric",
        "calibration_epoch": "cal-7",
        "map_id": "map-2",
        "source_event_ids": ["camera:12", "imu:33"],
    }


def test_scene_snapshot_serializes_units_axis_and_matrix_convention() -> None:
    root = SceneNode("/World", "/", "Xform", IDENTITY4, {"semantic": "room"})
    child = SceneNode("/World/Chair", "/World", "Xform", IDENTITY4, {"class": "furniture"})
    snap = SceneSnapshot("scene-1", "demo.usda", "fixture:scene-1", 500, 25,
                         UpAxis.Z, Handedness.RIGHT, 0.01, (root, child))
    result = snap.to_dict()
    assert result["matrix_convention"] == "column-vector-local-to-parent"
    assert result["meters_per_unit"] == 0.01
    assert result["nodes"][1]["parent_path"] == "/World"


def test_scene_snapshot_composes_local_transforms_in_column_vector_order() -> None:
    translate_x = ((1, 0, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    translate_y = ((1, 0, 0, 0), (0, 1, 0, 2), (0, 0, 1, 0), (0, 0, 0, 1))
    parent = SceneNode("/World", "/", "Xform", translate_x)
    child = SceneNode("/World/Chair", "/World", "Xform", translate_y)
    scene = SceneSnapshot("scene", "stage", "src", 10, 1, UpAxis.Y, Handedness.RIGHT, 1.0, (parent, child))
    transform = scene.world_transform("/World/Chair")
    assert (transform[0][3], transform[1][3], transform[2][3]) == pytest.approx((1.0, 2.0, 0.0))
    with pytest.raises(KeyError, match="scene path not found"):
        scene.world_transform("/World/Missing")


def test_world_transform_meters_converts_stage_units_without_changing_rotation() -> None:
    translate_x = ((1, 0, 0, 100), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    translate_y = ((1, 0, 0, 0), (0, 1, 0, 200), (0, 0, 1, 0), (0, 0, 0, 1))
    parent = SceneNode("/World", "/", "Xform", translate_x)
    child = SceneNode("/World/Chair", "/World", "Xform", translate_y)
    scene = SceneSnapshot("scene", "stage", "src", 10, 1, UpAxis.Z, Handedness.RIGHT, 0.01, (parent, child))
    raw = scene.world_transform("/World/Chair")
    metric = scene.world_transform_meters("/World/Chair")
    assert (raw[0][3], raw[1][3], raw[2][3]) == pytest.approx((100.0, 200.0, 0.0))
    assert (metric[0][3], metric[1][3], metric[2][3]) == pytest.approx((1.0, 2.0, 0.0))
    assert metric[0][0] == raw[0][0] and metric[1][1] == raw[1][1]


def test_scene_snapshot_rejects_duplicate_and_orphan_paths() -> None:
    node = SceneNode("/World", "/", "Xform", IDENTITY4)
    with pytest.raises(ValueError, match="unique"):
        SceneSnapshot("s", "stage", "src", 0, 0, UpAxis.Y, Handedness.RIGHT, 1.0, (node, node))
    orphan = SceneNode("/World/Chair", "/World", "Xform", IDENTITY4)
    with pytest.raises(ValueError, match="missing parent"):
        SceneSnapshot("s", "stage", "src", 0, 0, UpAxis.Y, Handedness.RIGHT, 1.0, (orphan,))


def test_scene_snapshot_requires_direct_parent_relation() -> None:
    root = SceneNode("/World", "/", "Xform", IDENTITY4)
    nested = SceneNode("/World/Room/Chair", "/World", "Xform", IDENTITY4)
    with pytest.raises(ValueError, match="direct parent"):
        SceneSnapshot("s", "stage", "src", 0, 0, UpAxis.Y, Handedness.RIGHT, 1.0, (root, nested))
    unparented = SceneNode("/Orphan", None, "Xform", IDENTITY4)
    with pytest.raises(ValueError, match="direct parent"):
        SceneSnapshot("s", "stage", "src", 0, 0, UpAxis.Y, Handedness.RIGHT, 1.0, (unparented,))


def test_scene_node_rejects_non_affine_and_nonfinite_matrix() -> None:
    with pytest.raises(ValueError, match="homogeneous"):
        SceneNode("/A", "/", "Xform", ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 1)))
    bad = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, float("nan"), 0), (0, 0, 0, 1))
    with pytest.raises(ValueError, match="finite"):
        SceneNode("/A", "/", "Xform", bad)


def test_scene_snapshot_node_limit_is_fail_closed() -> None:
    node = SceneNode("/World", "/", "Xform", IDENTITY4)
    with pytest.raises(ValueError, match="max_nodes"):
        SceneSnapshot("s", "stage", "src", 0, 0, UpAxis.Y, Handedness.RIGHT, 1.0, (node,), max_nodes=0)


def test_orb_slam3_adapter_normalizes_pose_with_provenance() -> None:
    pose = ORBSLAM3Adapter().adapt(sample_pose())
    assert pose.provider_id == "orb_slam3"
    assert pose.position_m == (1.0, 2.0, 3.0)
    assert pose.source_event_ids == ("camera:12", "imu:33")
    assert pose.to_dict()["scale_status"] == "metric"


def test_vins_fusion_adapter_is_a_separate_provider() -> None:
    payload = sample_pose("vins_fusion")
    pose = VINSFusionAdapter().adapt(payload)
    assert pose.provider_id == "vins_fusion"
    payload["provider_id"] = "orb_slam3"
    with pytest.raises(ValueError, match="provider_id mismatch"):
        VINSFusionAdapter().adapt(payload)


@pytest.mark.parametrize("field,value,match", [
    ("orientation_xyzw", [0, 0, 0, 2], "unit quaternion"),
    ("scale_status", "maybe_metric", "scale_status"),
    ("tracking_state", "unknown", "tracking_state"),
    ("source_event_ids", [], "source_event_ids"),
    ("timestamp_uncertainty_ns", -1, "non-negative"),
])
def test_provider_adapter_rejects_incomplete_or_invalid_pose(field, value, match) -> None:
    payload = sample_pose()
    payload[field] = value
    with pytest.raises(ValueError, match=match):
        ORBSLAM3Adapter().adapt(payload)


def test_covariance_requires_symmetric_positive_semidefinite_matrix() -> None:
    payload = sample_pose()
    payload["covariance_6x6"] = [list(row) for row in ZERO6]
    payload["covariance_6x6"][0][1] = 1.0
    with pytest.raises(ValueError, match="symmetric"):
        ORBSLAM3Adapter().adapt(payload)
    payload = sample_pose()
    covariance = [list(row) for row in ZERO6]
    covariance[0][0] = -1.0
    payload["covariance_6x6"] = covariance
    with pytest.raises(ValueError, match="positive semidefinite"):
        ORBSLAM3Adapter().adapt(payload)


def test_monocular_scale_can_be_reported_unobservable_without_faking_metric_pose() -> None:
    payload = sample_pose()
    payload["scale_status"] = "unobservable"
    pose = ORBSLAM3Adapter().adapt(payload)
    assert pose.scale_status is ScaleStatus.UNOBSERVABLE


def test_usd_matrix_is_transposed_to_column_vector_convention() -> None:
    # USD row-vector translation sits in the final row; the SDK transposes it.
    usd_matrix = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (1.25, 2.5, 3.75, 1))
    normalized = OpenUSDSceneAdapter._matrix_to_column_vector(usd_matrix)
    assert normalized[0][3] == 1.25
    assert normalized[1][3] == 2.5
    assert normalized[2][3] == 3.75
    assert normalized[3] == (0.0, 0.0, 0.0, 1.0)


def test_openusd_stage_adapter_traverses_allowlisted_attributes_and_axis(monkeypatch) -> None:
    class Attr:
        def __init__(self, value): self.value = value
        def IsValid(self): return True
        def Get(self): return self.value

    class Layer:
        identifier = "fixture.usda"

    class Prim:
        def __init__(self, path, type_name, matrix=IDENTITY4, attrs=None):
            self.path, self.type_name, self.matrix, self.attrs = path, type_name, matrix, attrs or {}
        def GetPath(self): return self.path
        def GetTypeName(self): return self.type_name
        def GetAttribute(self, name): return Attr(self.attrs[name]) if name in self.attrs else None

    class Stage:
        def __init__(self):
            self.prims = [Prim("/World", "Xform", attrs={"semantic:label": "test-room", "secret": "omit"}),
                          Prim("/World/Chair", "Xform", attrs={"semantic:label": "chair"})]
        def GetRootLayer(self): return Layer()
        def Traverse(self): return iter(self.prims)

    class Xformable:
        def __init__(self, prim): self.prim = prim
        def __bool__(self): return True
        def GetLocalTransformation(self): return self.prim.matrix

    usdgeom = types.ModuleType("pxr.UsdGeom")
    usdgeom.GetStageUpAxis = lambda stage: "Z"
    usdgeom.GetStageMetersPerUnit = lambda stage: 0.01
    usdgeom.Xformable = Xformable
    pxr = types.ModuleType("pxr")
    pxr.UsdGeom = usdgeom
    monkeypatch.setitem(sys.modules, "pxr", pxr)
    monkeypatch.setitem(sys.modules, "pxr.UsdGeom", usdgeom)

    usd_matrix = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0.1, 0.2, 0.3, 1))
    stage = Stage()
    stage.prims[0].matrix = usd_matrix
    snapshot = OpenUSDSceneAdapter.from_stage(stage, scene_id="scene", source_ref="fixture:usd",
                                              captured_at_ns=1_000, attribute_allowlist=("semantic:label",))
    assert snapshot.up_axis is UpAxis.Z
    assert snapshot.nodes[0].local_transform_4x4[0][3] == 0.1
    assert snapshot.nodes[0].attributes["semantic:label"] == "test-room"
    assert "secret" not in snapshot.nodes[0].attributes
    assert len(snapshot.nodes) == 2


def test_openusd_adapter_refuses_partial_snapshot_when_node_limit_exceeded(monkeypatch) -> None:
    class Layer: identifier = "large.usda"
    class Prim:
        def GetPath(self): return "/World"
        def GetTypeName(self): return "Xform"
        def GetAttribute(self, name): return None
    class Stage:
        def GetRootLayer(self): return Layer()
        def Traverse(self): return iter((Prim(), Prim()))
    class Xformable:
        def __init__(self, prim): pass
        def __bool__(self): return False
    usdgeom = types.ModuleType("pxr.UsdGeom")
    usdgeom.GetStageUpAxis = lambda stage: "Y"
    usdgeom.GetStageMetersPerUnit = lambda stage: 1.0
    usdgeom.Xformable = Xformable
    pxr = types.ModuleType("pxr")
    pxr.UsdGeom = usdgeom
    monkeypatch.setitem(sys.modules, "pxr", pxr)
    monkeypatch.setitem(sys.modules, "pxr.UsdGeom", usdgeom)
    with pytest.raises(ValueError, match="no partial snapshot"):
        OpenUSDSceneAdapter.from_stage(Stage(), scene_id="s", source_ref="fixture", captured_at_ns=0, max_nodes=1)


def test_schema_files_are_valid_json_and_define_v1_contracts() -> None:
    schemas = Path(__file__).parents[1] / "schemas"
    packaged_schemas = Path(__file__).parents[1] / "src" / "oranthra" / "schemas"
    for name in ("spatial_scene_snapshot_v1.schema.json", "localization_estimate_v1.schema.json", "trajectory_metrics_v1.schema.json"):
        schema = json.loads((schemas / name).read_text())
        assert schema["$schema"].endswith("2020-12/schema")
        assert schema["properties"]["schema_version"]["const"] == "1.0"
        Draft202012Validator.check_schema(schema)
        assert (packaged_schemas / name).read_bytes() == (schemas / name).read_bytes()

    scene = SceneSnapshot(
        "scene-test", "fixture.usda", "fixture:scene", 100, 10,
        UpAxis.Y, Handedness.RIGHT, 1.0,
        (SceneNode("/World", "/", "Xform", IDENTITY4),),
    ).to_dict()
    scene_schema = json.loads((packaged_schemas / "spatial_scene_snapshot_v1.schema.json").read_text())
    Draft202012Validator(scene_schema).validate(scene)

    estimate = ORBSLAM3Adapter().adapt(sample_pose()).to_dict()
    pose_schema = json.loads((packaged_schemas / "localization_estimate_v1.schema.json").read_text())
    Draft202012Validator(pose_schema).validate(estimate)
