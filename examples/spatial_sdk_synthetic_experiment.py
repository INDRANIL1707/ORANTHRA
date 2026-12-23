"""Run a deterministic synthetic SE(3)/Sim(3) evaluation smoke experiment.

From the repository root:
    PYTHONPATH=src python examples/spatial_sdk_synthetic_experiment.py --output experiments/spatial_sdk_v0.23/trajectory_eval_synthetic_v1.json

This validates alignment arithmetic only. It is not an ORB-SLAM3/VINS-Fusion
run, a real OpenUSD test, or measured device evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from oranthra.spatial_sdk import ScaleStatus, TrackingState
from oranthra.trajectory_eval import AlignmentMode, PoseTrajectory, TrajectorySample, evaluate_trajectories

POSITIONS = (
    (0.0, 0.0, 0.0),
    (1.0, 0.0, 0.0),
    (1.0, 1.0, 0.0),
    (1.0, 1.0, 1.0),
    (2.0, 1.0, 1.0),
    (2.0, 2.0, 1.0),
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_run(name: str, positions, quaternion, *, scale_status: ScaleStatus,
             provider_id: str, configuration: dict[str, Any]) -> PoseTrajectory:
    config_sha = digest(json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode())
    sample_data = []
    samples = []
    for i, position in enumerate(positions):
        item = {
            "timestamp_ns": i * 10_000_000,
            "position_m": [float(v) for v in position],
            "orientation_xyzw": [float(v) for v in quaternion],
            "tracking_state": TrackingState.TRACKING.value,
        }
        sample_data.append(item)
        samples.append(TrajectorySample(
            timestamp_ns=item["timestamp_ns"],
            position_m=tuple(item["position_m"]),
            orientation_xyzw=tuple(item["orientation_xyzw"]),
            tracking_state=TrackingState.TRACKING,
            timestamp_uncertainty_ns=100,
            source_ref=f"synthetic:{name}:{i}",
        ))
    return PoseTrajectory(
        trajectory_id=name,
        provider_id=provider_id,
        frame_id="reference-world" if name == "reference" else f"{name}-world",
        scale_status=scale_status,
        samples=tuple(samples),
        dataset_id="oranthra-synthetic-trajectory-v1",
        configuration_sha256=config_sha,
        artifact_sha256=digest(json.dumps(sample_data, sort_keys=True, separators=(",", ":")).encode()),
    )


def run_case(scale: float, alignment: AlignmentMode, angle: float, translation: np.ndarray) -> dict[str, Any]:
    reference_positions = np.asarray(POSITIONS, dtype=np.float64)
    rotation = np.array([[math.cos(angle), -math.sin(angle), 0.0],
                         [math.sin(angle), math.cos(angle), 0.0],
                         [0.0, 0.0, 1.0]])
    estimate_positions = (rotation.T @ (reference_positions - translation).T).T / scale
    q_rotation_inverse = (0.0, 0.0, -math.sin(angle / 2), math.cos(angle / 2))
    reference = make_run("reference", reference_positions, (0.0, 0.0, 0.0, 1.0),
                         scale_status=ScaleStatus.METRIC, provider_id="synthetic-ground-truth",
                         configuration={"source": "hand-authored-reference", "units": "metres"})
    estimated = make_run("synthetic-estimate", estimate_positions, q_rotation_inverse,
                         scale_status=ScaleStatus.METRIC if scale == 1.0 else ScaleStatus.UNOBSERVABLE,
                         provider_id="synthetic-estimator",
                         configuration={"scale_factor_injected": scale, "rotation_rad": angle,
                                        "translation_m": translation.tolist()})
    metrics = evaluate_trajectories(reference, estimated, alignment=alignment)
    limit = 1e-8 if alignment is AlignmentMode.SE3 else 1e-7
    assert metrics.translation_ate_rmse_m < limit, metrics.to_dict()
    assert metrics.rotation_ate_rmse_rad < 1e-7, metrics.to_dict()
    assert metrics.translation_rpe_rmse_m is not None and metrics.translation_rpe_rmse_m < 1e-7
    assert metrics.rotation_rpe_rmse_rad is not None and metrics.rotation_rpe_rmse_rad < 1e-7
    return {
        "alignment_test": "known rigid transform" if alignment is AlignmentMode.SE3 else "known similarity transform",
        "injected_scale": scale,
        "expected_alignment_scale": scale,
        "result": metrics.to_dict(),
        "assertions": {
            "ate_translation_within_tolerance": True,
            "ate_rotation_within_tolerance": True,
            "rpe_translation_within_tolerance": True,
            "rpe_rotation_within_tolerance": True,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="optional JSON report path; stdout is used when omitted")
    args = parser.parse_args()
    report = {
        "schema_version": "1.0",
        "experiment_id": "ORANTHRA-SPATIAL-SDK-SYNTHETIC-001",
        "evidence_class": "synthetic algebraic fixture",
        "physical_or_native_backend_executed": False,
        "openusd_live_stage_executed": False,
        "dataset": "hand-authored deterministic six-pose non-collinear trajectory",
        "method": "Known rigid or similarity transform is injected into a trajectory, then estimated-to-reference alignment and translational/rotational ATE/RPE are evaluated.",
        "note": "This validates the evaluation math and does not measure ORB-SLAM3, VINS-Fusion, OpenUSD or a physical device.",
        "se3_case": run_case(1.0, AlignmentMode.SE3, math.pi / 2, np.array([4.0, -2.0, 0.5])),
        "sim3_case": run_case(2.5, AlignmentMode.SIM3, 0.4, np.array([0.25, -1.0, 2.0])),
    }
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
