from __future__ import annotations

import math

import numpy as np
import pytest

from oranthra.spatial import (
    GazeFusion, GazeFusionStatus, GazeObservation, RigidTransform,
    SpatialPointObservation, SpatialStatus, SpatialTrackingEngine,
    WorldGazeObservation,
)


def cov3(value=0.01):
    return ((value, 0.0, 0.0), (0.0, value, 0.0), (0.0, 0.0, value))


def cov6(position=0.001, rotation=1e-5):
    result = np.diag([position, position, position, rotation, rotation, rotation])
    return tuple(tuple(float(v) for v in row) for row in result)


def identity_transform(source="camera", target="world", version="extrinsic-v1", start=0, end=None):
    return RigidTransform(
        source, target,
        ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
        (0.1, -0.2, 0.3), cov6(), version, start, end,
    )


def gaze(event_id, source, direction=(0, 0, 1), time_ns=1_000_000, uncertainty=100_000,
         frame="world", sigma=math.radians(1.0), quality=0.9, origin=(0, 0, 0)):
    return WorldGazeObservation(
        event_id, source, time_ns, uncertainty, frame, "eye-v1", "world-v1",
        origin, direction, cov3(), sigma, quality,
    )


def test_rigid_transform_maps_point_and_propagates_covariance():
    transform = identity_transform()
    point, covariance = transform.map_point((1, 2, 3), cov3(0.02))
    assert point == pytest.approx((1.1, 1.8, 3.3))
    cov = np.asarray(covariance)
    assert np.allclose(cov, cov.T)
    assert np.linalg.eigvalsh(cov).min() >= -1e-9
    assert np.trace(cov) > np.trace(np.asarray(cov3(0.02)))


def test_rigid_transform_maps_and_normalizes_direction():
    transform = identity_transform()
    assert transform.map_direction((0, 0, 5)) == pytest.approx((0, 0, 1))
    with pytest.raises(ValueError):
        transform.map_direction((0, 0, 0))


def test_rigid_transform_rejects_reflection_scale_and_bad_covariance():
    with pytest.raises(ValueError):
        RigidTransform("a", "b", ((-1,0,0),(0,1,0),(0,0,1)), (0,0,0), cov6(), "x")
    with pytest.raises(ValueError):
        RigidTransform("a", "b", ((2,0,0),(0,1,0),(0,0,1)), (0,0,0), cov6(), "x")
    bad = np.diag([1,1,1,1,1,-1])
    with pytest.raises(ValueError):
        RigidTransform("a", "b", np.eye(3), (0,0,0), tuple(map(tuple,bad)), "x")


def test_transform_validity_bounds_are_enforced():
    transform = identity_transform(start=100, end=200)
    transform.require_valid_at(100)
    transform.require_valid_at(200)
    with pytest.raises(ValueError):
        transform.require_valid_at(99)
    with pytest.raises(ValueError):
        transform.require_valid_at(201)


def test_point_observation_requires_host_monotonic_time_and_psd_covariance():
    with pytest.raises(ValueError):
        SpatialPointObservation("p", "imu", 1, 10, 1, "imu", "cal", (0,0,0), cov3(), clock_domain="device")
    bad = ((1,0,0),(0,-1,0),(0,0,1))
    with pytest.raises(ValueError):
        SpatialPointObservation("p", "imu", 1, 10, 1, "imu", "cal", (0,0,0), bad)


def test_spatial_engine_transforms_valid_point_and_preserves_provenance():
    transform = identity_transform()
    point = SpatialPointObservation("p", "imu", 5, 1_000_000, 100, "camera", "intrinsic-v2",
                                    (1,2,3), cov3(0.01), 0.8)
    result = SpatialTrackingEngine().transform_point(point, transform)
    assert result.status is SpatialStatus.ACCEPTED
    assert result.observation.position_m == pytest.approx((1.1,1.8,3.3))
    assert result.observation.coordinate_frame == "world"
    assert result.observation.input_calibration_version == "intrinsic-v2"
    assert result.observation.transform_calibration_version == "extrinsic-v1"
    assert result.observation.quality == pytest.approx(0.8)


def test_spatial_engine_rejects_wrong_frame_and_stale_calibration():
    engine = SpatialTrackingEngine()
    transform = identity_transform(start=10, end=20)
    point = SpatialPointObservation("p","imu",0,5,0,"other","i",(0,0,0),cov3())
    assert engine.transform_point(point, transform).status is SpatialStatus.INVALID_FRAME
    point2 = SpatialPointObservation("p2","imu",0,5,0,"camera","i",(0,0,0),cov3())
    assert engine.transform_point(point2, transform).status is SpatialStatus.STALE_CALIBRATION


def test_gaze_observation_validates_direction_and_clock_domain():
    with pytest.raises(ValueError):
        GazeObservation("g","eye",1,1_000_000,100,"eye","cal",(0,0,0),(0,0,0),cov3(),0.01)
    with pytest.raises(ValueError):
        GazeObservation("g","eye",1,1_000_000,100,"eye","cal",(0,0,0),(0,0,1),cov3(),0.01,
                        clock_domain="eye-ticks")


def test_gaze_transform_propagates_pose_uncertainty_and_calibration_version():
    transform=identity_transform(source="eye",version="eye-world-v3")
    raw=GazeObservation("g","eye",1,1_000_000,100,"eye","eye-cal-v2",(0,0,0),(0,0,1),cov3(),0.01)
    result=SpatialTrackingEngine().transform_gaze(raw,transform)
    assert result.status is SpatialStatus.ACCEPTED
    assert result.observation.direction == pytest.approx((0,0,1))
    assert result.observation.transform_calibration_version == "eye-world-v3"
    assert result.observation.angular_uncertainty_rad >= raw.angular_uncertainty_rad


def test_gaze_fusion_weights_by_quality_and_uncertainty():
    fusion=GazeFusion()
    observations=[
        gaze("a","eye-left",direction=(0.0,0,1),quality=0.95,sigma=math.radians(0.5),origin=(0,0,0)),
        gaze("b","eye-right",direction=(0.01,0,1),quality=0.70,sigma=math.radians(2.0),origin=(0.01,0,0)),
    ]
    result=fusion.fuse(observations)
    assert result.status is GazeFusionStatus.FUSED
    assert result.direction[2] > 0.999
    assert result.origin_m[0] > 0
    assert result.angular_uncertainty_rad < math.radians(1)
    assert result.sources == ("eye-left","eye-right")


def test_gaze_fusion_rejects_direction_conflict():
    result=GazeFusion(max_direction_disagreement_rad=math.radians(10)).fuse([
        gaze("a","left",direction=(0,0,1)),
        gaze("b","right",direction=(1,0,0)),
    ])
    assert result.status is GazeFusionStatus.DIRECTION_CONFLICT
    assert result.direction is None


def test_gaze_fusion_rejects_temporal_mismatch():
    result=GazeFusion(max_time_skew_ns=100).fuse([
        gaze("a","left",time_ns=1_000,uncertainty=10),
        gaze("b","right",time_ns=10_000,uncertainty=10),
    ])
    assert result.status is GazeFusionStatus.TEMPORAL_MISMATCH


def test_gaze_fusion_requires_two_observations_and_common_frame():
    fusion=GazeFusion()
    assert fusion.fuse([gaze("a","left")]).status is GazeFusionStatus.INSUFFICIENT
    result=fusion.fuse([gaze("a","left",frame="world"),gaze("b","right",frame="camera")])
    assert result.status is GazeFusionStatus.DIRECTION_CONFLICT


def test_gaze_zero_quality_cannot_be_the_only_evidence():
    fusion=GazeFusion()
    result=fusion.fuse([gaze("a","left",quality=0),gaze("b","right",quality=0)])
    assert result.status is GazeFusionStatus.INSUFFICIENT



def test_world_gaze_observation_rejects_invalid_uncertainty_and_covariance():
    with pytest.raises(ValueError):
        WorldGazeObservation("x", "eye", 10, 2, "world", "eye-v1", "world-v1",
                             (0, 0, 0), (0, 0, 1), cov3(), float("nan"), 0.9)
    with pytest.raises(ValueError):
        WorldGazeObservation("x", "eye", 10, 2, "world", "eye-v1", "world-v1",
                             (0, 0, 0), (0, 0, 1), ((1,0,0),(0,-1,0),(0,0,1)), 0.01, 0.9)
    with pytest.raises(ValueError):
        WorldGazeObservation("x", "eye", 10, 2, "world", "eye-v1", "world-v1",
                             (0, 0, 0), (0, 0, 0), cov3(), 0.01, 0.9)
