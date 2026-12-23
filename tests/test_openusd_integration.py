from __future__ import annotations

from pathlib import Path

import pytest

from oranthra.spatial_sdk import OpenUSDSceneAdapter, UpAxis


def test_real_usd_fixture_stage_units_local_world_and_metric_transforms() -> None:
    pytest.importorskip("pxr.Usd", reason="install the optional openusd extra to run live pxr integration")
    from pxr import Usd  # type: ignore[import-not-found]

    fixture = Path(__file__).parent / "fixtures" / "spatial_scene_minimal_v1.usda"
    stage = Usd.Stage.Open(str(fixture))
    assert stage is not None
    snapshot = OpenUSDSceneAdapter.from_stage(
        stage,
        scene_id="usd-fixture-v1",
        source_ref="fixture:spatial_scene_minimal_v1.usda",
        captured_at_ns=1_000_000,
        timestamp_uncertainty_ns=100,
        attribute_allowlist=("semantic:label",),
    )

    assert snapshot.up_axis is UpAxis.Z
    assert snapshot.meters_per_unit == pytest.approx(0.01)
    assert {node.path for node in snapshot.nodes} == {"/World", "/World/Chair"}
    chair = next(node for node in snapshot.nodes if node.path == "/World/Chair")
    assert chair.attributes["semantic:label"] == "chair"
    stage_units = snapshot.world_transform("/World/Chair")
    metric_units = snapshot.world_transform_meters("/World/Chair")
    assert (stage_units[0][3], stage_units[1][3], stage_units[2][3]) == pytest.approx((1.1, 2.2, 3.3))
    assert (metric_units[0][3], metric_units[1][3], metric_units[2][3]) == pytest.approx((0.011, 0.022, 0.033))
