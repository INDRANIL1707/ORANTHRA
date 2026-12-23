from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from jsonschema import Draft202012Validator

from oranthra.spatial_sdk import ScaleStatus, TrackingState
from oranthra.trajectory_eval import AlignmentMode, PoseTrajectory, TrajectorySample, evaluate_trajectories

CONFIG = "a" * 64
ARTIFACT = "b" * 64
GROUND_POSITIONS = (
    (0.0, 0.0, 0.0),
    (1.0, 0.0, 0.0),
    (1.0, 1.0, 0.0),
    (1.0, 1.0, 1.0),
    (2.0, 1.0, 1.0),
    (2.0, 2.0, 1.0),
)
IDENTITY_Q = (0.0, 0.0, 0.0, 1.0)


def make_trajectory(
    trajectory_id: str,
    positions=GROUND_POSITIONS,
    *,
    timestamps=None,
    orientations=None,
    tracking_states=None,
    frame_id="world",
    scale_status=ScaleStatus.METRIC,
    provider_id="test-provider",
    dataset_id="fixture-sequence-v1",
    artifact_sha=ARTIFACT,
):
    if timestamps is None:
        timestamps = [i * 10_000_000 for i in range(len(positions))]
    if orientations is None:
        orientations = [IDENTITY_Q for _ in positions]
    if tracking_states is None:
        tracking_states = [TrackingState.TRACKING for _ in positions]
    samples = tuple(
        TrajectorySample(t, p, q, state, timestamp_uncertainty_ns=100, source_ref=f"{trajectory_id}:{i}")
        for i, (t, p, q, state) in enumerate(zip(timestamps, positions, orientations, tracking_states))
    )
    return PoseTrajectory(
        trajectory_id=trajectory_id,
        provider_id=provider_id,
        frame_id=frame_id,
        scale_status=scale_status,
        samples=samples,
        dataset_id=dataset_id,
        configuration_sha256=CONFIG,
        artifact_sha256=artifact_sha,
    )


def test_identical_trajectories_have_zero_ate_rpe_and_reproducible_protocol_hash():
    reference = make_trajectory("reference", provider_id="ground-truth")
    estimated = make_trajectory("estimate", provider_id="orb_slam3")
    result = evaluate_trajectories(reference, estimated)
    assert result.matched_pose_count == len(GROUND_POSITIONS)
    assert result.translation_ate_rmse_m == pytest.approx(0.0, abs=1e-10)
    assert result.rotation_ate_rmse_rad == pytest.approx(0.0, abs=1e-10)
    assert result.translation_rpe_rmse_m == pytest.approx(0.0, abs=1e-10)
    assert result.rotation_rpe_rmse_rad == pytest.approx(0.0, abs=1e-10)
    assert len(result.evaluation_protocol_sha256) == 64
    assert result.to_dict()["schema_version"] == "1.0"
    assert result.evaluation_protocol_sha256 == evaluate_trajectories(reference, estimated).evaluation_protocol_sha256


def test_se3_alignment_removes_known_rigid_frame_offset():
    reference_positions = np.asarray(GROUND_POSITIONS)
    angle = math.radians(150)
    rotation = np.array([[math.cos(angle), -math.sin(angle), 0.0],
                         [math.sin(angle), math.cos(angle), 0.0],
                         [0.0, 0.0, 1.0]])
    translation = np.array([4.0, -2.0, 0.5])
    estimated_positions = (rotation.T @ (reference_positions - translation).T).T
    q_rotation = (0.0, 0.0, math.sin(angle / 2), math.cos(angle / 2))
    estimated_q = (0.0, 0.0, -q_rotation[2], q_rotation[3])
    estimated = make_trajectory("estimated-offset", [tuple(p) for p in estimated_positions],
                                orientations=[estimated_q] * len(estimated_positions),
                                frame_id="camera-world")
    reference = make_trajectory("reference", frame_id="map-world", provider_id="ground-truth")
    result = evaluate_trajectories(reference, estimated, alignment=AlignmentMode.SE3)
    assert result.alignment is AlignmentMode.SE3
    assert result.translation_ate_rmse_m < 1e-9
    assert result.rotation_ate_rmse_rad < 1e-7
    assert result.translation_rpe_rmse_m < 1e-8


def test_sim3_alignment_reports_scale_and_warns_that_metric_scale_was_removed():
    reference_positions = np.asarray(GROUND_POSITIONS)
    angle = 0.4
    rotation = np.array([[math.cos(angle), -math.sin(angle), 0.0],
                         [math.sin(angle), math.cos(angle), 0.0],
                         [0.0, 0.0, 1.0]])
    translation = np.array([0.25, -1.0, 2.0])
    scale = 2.5
    estimated_positions = (rotation.T @ (reference_positions - translation).T).T / scale
    q_rotation = (0.0, 0.0, math.sin(angle / 2), math.cos(angle / 2))
    estimated_q = (0.0, 0.0, -q_rotation[2], q_rotation[3])
    estimated = make_trajectory("mono-scale-unknown", [tuple(p) for p in estimated_positions],
                                orientations=[estimated_q] * len(estimated_positions),
                                frame_id="slam-world", scale_status=ScaleStatus.UNOBSERVABLE)
    reference = make_trajectory("metric-reference", provider_id="ground-truth")
    result = evaluate_trajectories(reference, estimated, alignment=AlignmentMode.SIM3)
    assert result.alignment_scale == pytest.approx(scale, rel=1e-8)
    assert result.translation_ate_rmse_m < 1e-8
    assert result.scale_alignment_warning is not None
    assert "metric-scale accuracy" in result.scale_alignment_warning


def test_timestamp_matching_is_one_to_one_and_counts_unmatched_samples():
    reference = make_trajectory("reference", timestamps=[100, 200, 300, 400, 500, 600])
    estimated = make_trajectory("estimate", timestamps=[102, 203, 330, 402, 700, 800])
    result = evaluate_trajectories(reference, estimated, timestamp_tolerance_ns=5)
    assert result.matched_pose_count == 3
    assert result.unmatched_reference_count == 3
    assert result.unmatched_estimated_count == 3


def test_lost_tracking_estimates_are_excluded_and_reported():
    states = [TrackingState.TRACKING, TrackingState.LOST, TrackingState.TRACKING,
              TrackingState.TRACKING, TrackingState.LOST, TrackingState.TRACKING]
    estimated = make_trajectory("estimate", tracking_states=states)
    reference = make_trajectory("reference", provider_id="ground-truth")
    result = evaluate_trajectories(reference, estimated)
    assert result.excluded_estimated_count == 2
    assert result.matched_pose_count == 4
    assert result.unmatched_reference_count == 2


def test_none_alignment_rejects_different_frames_and_unaligned_truth():
    reference = make_trajectory("reference")
    other_frame = make_trajectory("estimate", frame_id="different-world")
    with pytest.raises(ValueError, match="identical frame_id"):
        evaluate_trajectories(reference, other_frame)
    non_metric = make_trajectory("bad-truth", scale_status=ScaleStatus.UNVERIFIED)
    with pytest.raises(ValueError, match="reference trajectory must declare metric scale"):
        evaluate_trajectories(non_metric, make_trajectory("estimate"))


def test_trajectory_requires_ordered_timestamps_unit_quaternions_and_hashes():
    with pytest.raises(ValueError, match="strictly increasing"):
        make_trajectory("bad", timestamps=[1, 2, 2, 4, 5, 6])
    with pytest.raises(ValueError, match="unit quaternion"):
        TrajectorySample(1, (0, 0, 0), (0, 0, 0, 2))
    sample = TrajectorySample(1, (0, 0, 0), IDENTITY_Q)
    with pytest.raises(ValueError, match="SHA-256"):
        PoseTrajectory("bad", "p", "f", ScaleStatus.METRIC, (sample,), "d", "not-hash")


def test_se3_alignment_rejects_underconstrained_collinear_trajectory():
    positions = ((0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0))
    reference = make_trajectory("reference", positions)
    estimated = make_trajectory("estimated", positions, frame_id="different-frame")
    with pytest.raises(ValueError, match="collinear or collapsed"):
        evaluate_trajectories(reference, estimated, alignment=AlignmentMode.SE3)


def test_single_pose_trajectory_reports_ate_but_not_rpe():
    one = ((1.0, 2.0, 3.0),)
    reference = make_trajectory("reference", one, timestamps=[1])
    estimated = make_trajectory("estimate", one, timestamps=[1])
    result = evaluate_trajectories(reference, estimated)
    assert result.matched_pose_count == 1
    assert result.translation_rpe_rmse_m is None
    assert result.rotation_rpe_rmse_rad is None


def test_metrics_report_validates_against_versioned_schema_and_keeps_provenance():
    reference = make_trajectory("reference", provider_id="ground-truth")
    estimated = make_trajectory("estimate", provider_id="orb_slam3")
    report = evaluate_trajectories(reference, estimated).to_dict()
    schema_dir = Path(__file__).parents[1] / "src" / "oranthra" / "schemas"
    schema = json.loads((schema_dir / "trajectory_metrics_v1.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(report)
    assert report["reference_artifact_sha256"] == ARTIFACT
    assert report["estimated_configuration_sha256"] == CONFIG
    canonical = Path(__file__).parents[1] / "schemas" / "trajectory_metrics_v1.schema.json"
    assert canonical.read_bytes() == (schema_dir / "trajectory_metrics_v1.schema.json").read_bytes()
