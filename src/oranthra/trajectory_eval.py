"""Reproducible translation/rotation trajectory evaluation for ORANTHRA SLAM bridges.

The evaluator measures trajectories supplied by a caller. It does not run a SLAM
system, download datasets, estimate a pose, or establish physical accuracy. All
positions are in metres; quaternions use x,y,z,w and map body vectors into world.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import re
from typing import Any, Iterable, Sequence

import numpy as np

from .spatial_sdk import ScaleStatus, TrackingState

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _non_negative_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _vector3(values: Sequence[float], name: str) -> tuple[float, float, float]:
    if len(values) != 3:
        raise ValueError(f"{name} must contain exactly 3 values")
    result = tuple(float(v) for v in values)
    if not all(math.isfinite(v) for v in result):
        raise ValueError(f"{name} values must be finite")
    return result  # type: ignore[return-value]


def _quaternion(values: Sequence[float], name: str) -> tuple[float, float, float, float]:
    if len(values) != 4:
        raise ValueError(f"{name} must contain x,y,z,w")
    result = tuple(float(v) for v in values)
    if not all(math.isfinite(v) for v in result):
        raise ValueError(f"{name} values must be finite")
    norm = math.sqrt(sum(v * v for v in result))
    if abs(norm - 1.0) > 1e-4:
        raise ValueError(f"{name} must be a unit quaternion")
    return tuple(v / norm for v in result)  # type: ignore[return-value]


def _quat_multiply(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    av, aw = a[:3], a[3]
    bv, bw = b[:3], b[3]
    return np.concatenate((aw * bv + bw * av + np.cross(av, bv), [aw * bw - float(np.dot(av, bv))]))


def _quat_conjugate(q: np.ndarray) -> np.ndarray:
    return np.array([-q[0], -q[1], -q[2], q[3]], dtype=np.float64)


def _quat_angle(a: np.ndarray, b: np.ndarray) -> float:
    error = _quat_multiply(_quat_conjugate(a), b)
    norm = float(np.linalg.norm(error))
    if norm < 1e-12:
        return 0.0
    w = min(1.0, max(0.0, abs(float(error[3] / norm))))
    return 2.0 * math.acos(w)


def _quat_to_matrix(q: Sequence[float]) -> np.ndarray:
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
        [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
        [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)],
    ], dtype=np.float64)


def _matrix_to_quat(matrix: np.ndarray) -> np.ndarray:
    """Convert a proper 3x3 rotation matrix to unit x,y,z,w quaternion."""
    m = matrix
    trace = float(np.trace(m))
    if trace > 0:
        s = math.sqrt(trace + 1.0) * 2.0
        q = np.array([(m[2, 1] - m[1, 2]) / s,
                      (m[0, 2] - m[2, 0]) / s,
                      (m[1, 0] - m[0, 1]) / s, 0.25 * s])
    else:
        i = int(np.argmax(np.diag(m)))
        if i == 0:
            s = math.sqrt(max(0.0, 1.0 + m[0, 0] - m[1, 1] - m[2, 2])) * 2.0
            q = np.array([0.25 * s, (m[0, 1] + m[1, 0]) / s,
                          (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s])
        elif i == 1:
            s = math.sqrt(max(0.0, 1.0 + m[1, 1] - m[0, 0] - m[2, 2])) * 2.0
            q = np.array([(m[0, 1] + m[1, 0]) / s, 0.25 * s,
                          (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s])
        else:
            s = math.sqrt(max(0.0, 1.0 + m[2, 2] - m[0, 0] - m[1, 1])) * 2.0
            q = np.array([(m[0, 2] + m[2, 0]) / s,
                          (m[1, 2] + m[2, 1]) / s, 0.25 * s,
                          (m[1, 0] - m[0, 1]) / s])
    norm = float(np.linalg.norm(q))
    if not math.isfinite(norm) or norm < 1e-12:
        raise ValueError("could not recover a valid alignment quaternion")
    return q / norm


class AlignmentMode(str, Enum):
    NONE = "none"
    SE3 = "se3"
    SIM3 = "sim3"


@dataclass(frozen=True)
class TrajectorySample:
    """One pose sample. Timestamp is in the declared trajectory clock domain."""
    timestamp_ns: int
    position_m: tuple[float, float, float]
    orientation_xyzw: tuple[float, float, float, float]
    tracking_state: TrackingState = TrackingState.TRACKING
    timestamp_uncertainty_ns: int = 0
    source_ref: str = "unknown"

    def __post_init__(self) -> None:
        _non_negative_int(self.timestamp_ns, "timestamp_ns")
        _non_negative_int(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        if not isinstance(self.tracking_state, TrackingState):
            raise ValueError("tracking_state must use a declared TrackingState")
        _text(self.source_ref, "source_ref")
        object.__setattr__(self, "position_m", _vector3(self.position_m, "position_m"))
        object.__setattr__(self, "orientation_xyzw", _quaternion(self.orientation_xyzw, "orientation_xyzw"))


@dataclass(frozen=True)
class PoseTrajectory:
    """A provenance-bearing run emitted by one provider for one dataset sequence."""
    trajectory_id: str
    provider_id: str
    frame_id: str
    scale_status: ScaleStatus
    samples: tuple[TrajectorySample, ...]
    dataset_id: str
    configuration_sha256: str
    artifact_sha256: str | None = None
    clock_domain: str = "monotonic-ns"

    def __post_init__(self) -> None:
        for name in ("trajectory_id", "provider_id", "frame_id", "dataset_id", "clock_domain"):
            _text(getattr(self, name), name)
        if not isinstance(self.scale_status, ScaleStatus):
            raise ValueError("scale_status must use a declared ScaleStatus")
        if not _SHA256_RE.fullmatch(self.configuration_sha256):
            raise ValueError("configuration_sha256 must be a lowercase SHA-256 hex digest")
        if self.artifact_sha256 is not None and not _SHA256_RE.fullmatch(self.artifact_sha256):
            raise ValueError("artifact_sha256 must be a lowercase SHA-256 hex digest when provided")
        samples = tuple(self.samples)
        if not samples:
            raise ValueError("trajectory must contain at least one sample")
        timestamps = [sample.timestamp_ns for sample in samples]
        if any(a >= b for a, b in zip(timestamps, timestamps[1:])):
            raise ValueError("trajectory timestamps must be strictly increasing")
        object.__setattr__(self, "samples", samples)


@dataclass(frozen=True)
class TrajectoryMetrics:
    """Metrics summary; missing RPE values are None if fewer than delta+1 poses match."""
    reference_trajectory_id: str
    estimated_trajectory_id: str
    reference_provider_id: str
    estimated_provider_id: str
    dataset_id: str
    alignment: AlignmentMode
    alignment_scale: float
    matched_pose_count: int
    excluded_estimated_count: int
    unmatched_estimated_count: int
    unmatched_reference_count: int
    timestamp_tolerance_ns: int
    rpe_delta_samples: int
    translation_ate_rmse_m: float
    translation_ate_median_m: float
    translation_ate_p95_m: float
    translation_ate_max_m: float
    rotation_ate_rmse_rad: float
    translation_rpe_rmse_m: float | None
    rotation_rpe_rmse_rad: float | None
    scale_alignment_warning: str | None
    reference_configuration_sha256: str
    estimated_configuration_sha256: str
    evaluation_protocol_sha256: str
    reference_artifact_sha256: str | None
    estimated_artifact_sha256: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "reference_trajectory_id": self.reference_trajectory_id,
            "estimated_trajectory_id": self.estimated_trajectory_id,
            "reference_provider_id": self.reference_provider_id,
            "estimated_provider_id": self.estimated_provider_id,
            "dataset_id": self.dataset_id,
            "alignment": self.alignment.value,
            "alignment_scale": self.alignment_scale,
            "matched_pose_count": self.matched_pose_count,
            "excluded_estimated_count": self.excluded_estimated_count,
            "unmatched_estimated_count": self.unmatched_estimated_count,
            "unmatched_reference_count": self.unmatched_reference_count,
            "timestamp_tolerance_ns": self.timestamp_tolerance_ns,
            "rpe_delta_samples": self.rpe_delta_samples,
            "translation_ate_rmse_m": self.translation_ate_rmse_m,
            "translation_ate_median_m": self.translation_ate_median_m,
            "translation_ate_p95_m": self.translation_ate_p95_m,
            "translation_ate_max_m": self.translation_ate_max_m,
            "rotation_ate_rmse_rad": self.rotation_ate_rmse_rad,
            "translation_rpe_rmse_m": self.translation_rpe_rmse_m,
            "rotation_rpe_rmse_rad": self.rotation_rpe_rmse_rad,
            "scale_alignment_warning": self.scale_alignment_warning,
            "reference_configuration_sha256": self.reference_configuration_sha256,
            "estimated_configuration_sha256": self.estimated_configuration_sha256,
            "evaluation_protocol_sha256": self.evaluation_protocol_sha256,
            "reference_artifact_sha256": self.reference_artifact_sha256,
            "estimated_artifact_sha256": self.estimated_artifact_sha256,
        }


def _match_samples(
    reference: Sequence[TrajectorySample],
    estimated: Sequence[TrajectorySample],
    tolerance_ns: int,
) -> tuple[list[tuple[TrajectorySample, TrajectorySample]], int, int]:
    """Greedy order-preserving one-to-one nearest timestamp matching."""
    pairs: list[tuple[TrajectorySample, TrajectorySample]] = []
    matched_reference_indices: set[int] = set()
    j = 0
    for est in estimated:
        lower, upper = est.timestamp_ns - tolerance_ns, est.timestamp_ns + tolerance_ns
        while j < len(reference) and reference[j].timestamp_ns < lower:
            j += 1
        candidates: list[int] = []
        k = j
        while k < len(reference) and reference[k].timestamp_ns <= upper:
            candidates.append(k)
            k += 1
        if not candidates:
            continue
        best = min(candidates, key=lambda idx: (abs(reference[idx].timestamp_ns - est.timestamp_ns), reference[idx].timestamp_ns))
        pairs.append((reference[best], est))
        matched_reference_indices.add(best)
        j = best + 1
    return pairs, len(reference) - len(matched_reference_indices), len(estimated) - len(pairs)


def _alignment(src: np.ndarray, dst: np.ndarray, mode: AlignmentMode) -> tuple[np.ndarray, float, np.ndarray]:
    """Find dst ~= scale * R * src + t using column-vector convention."""
    if mode is AlignmentMode.NONE:
        return np.eye(3), 1.0, np.zeros(3)
    if src.shape[0] < 3:
        raise ValueError("SE3/SIM3 alignment requires at least three matched poses")
    src_center, dst_center = src.mean(axis=0), dst.mean(axis=0)
    x, y = src - src_center, dst - dst_center
    if np.linalg.matrix_rank(x, tol=1e-10) < 2 or np.linalg.matrix_rank(y, tol=1e-10) < 2:
        raise ValueError("SE3/SIM3 alignment is underconstrained by collinear or collapsed positions")
    covariance = (y.T @ x) / len(src)
    u, singular_values, vt = np.linalg.svd(covariance)
    correction = np.eye(3)
    if np.linalg.det(u @ vt) < 0:
        correction[2, 2] = -1.0
    rotation = u @ correction @ vt
    scale = 1.0
    if mode is AlignmentMode.SIM3:
        variance = float(np.sum(x * x) / len(x))
        if variance < 1e-15:
            raise ValueError("SIM3 alignment source trajectory has no positional variance")
        scale = float(np.sum(singular_values * np.diag(correction)) / variance)
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("SIM3 alignment produced a non-positive scale")
    translation = dst_center - scale * (rotation @ src_center)
    return rotation, scale, translation


def evaluate_trajectories(
    reference: PoseTrajectory,
    estimated: PoseTrajectory,
    *,
    alignment: AlignmentMode = AlignmentMode.NONE,
    timestamp_tolerance_ns: int = 0,
    rpe_delta_samples: int = 1,
    accepted_tracking_states: Iterable[TrackingState] = (TrackingState.TRACKING, TrackingState.DEGRADED),
) -> TrajectoryMetrics:
    """Evaluate translational and rotational ATE/RPE for time-matched trajectories.

    SE3 alignment removes one rigid world-frame transform. SIM3 additionally estimates
    uniform scale and must be reported separately from metric-scale accuracy. RPE delta
    is a sample-count interval over the time-matched sequence, not a fixed time.
    """
    if not isinstance(alignment, AlignmentMode):
        raise ValueError("alignment must use a declared AlignmentMode")
    _non_negative_int(timestamp_tolerance_ns, "timestamp_tolerance_ns")
    if isinstance(rpe_delta_samples, bool) or not isinstance(rpe_delta_samples, int) or rpe_delta_samples < 1:
        raise ValueError("rpe_delta_samples must be a positive integer")
    if reference.dataset_id != estimated.dataset_id:
        raise ValueError("reference and estimated trajectories must use the same dataset_id")
    if reference.clock_domain != estimated.clock_domain:
        raise ValueError("reference and estimated trajectories must use the same clock_domain")
    if alignment is AlignmentMode.NONE and reference.frame_id != estimated.frame_id:
        raise ValueError("alignment='none' requires identical frame_id values")
    if reference.scale_status is not ScaleStatus.METRIC:
        raise ValueError("reference trajectory must declare metric scale")
    states = frozenset(accepted_tracking_states)
    if not states or any(not isinstance(state, TrackingState) for state in states):
        raise ValueError("accepted_tracking_states must be a non-empty set of TrackingState values")
    usable_estimated = tuple(sample for sample in estimated.samples if sample.tracking_state in states)
    excluded_estimated = len(estimated.samples) - len(usable_estimated)
    pairs, unmatched_reference, unmatched_estimated = _match_samples(reference.samples, usable_estimated, timestamp_tolerance_ns)
    if not pairs:
        raise ValueError("no trajectory poses matched within timestamp_tolerance_ns")
    if alignment is AlignmentMode.NONE:
        rotation, scale, translation = np.eye(3), 1.0, np.zeros(3)
    else:
        rotation, scale, translation = _alignment(
            np.asarray([est.position_m for _, est in pairs], dtype=np.float64),
            np.asarray([ref.position_m for ref, _ in pairs], dtype=np.float64),
            alignment,
        )
    align_q = _matrix_to_quat(rotation)
    ref_positions = np.asarray([ref.position_m for ref, _ in pairs], dtype=np.float64)
    est_positions = np.asarray([est.position_m for _, est in pairs], dtype=np.float64)
    aligned_positions = scale * (est_positions @ rotation.T) + translation
    position_errors = np.linalg.norm(aligned_positions - ref_positions, axis=1)
    ref_quats = [np.asarray(ref.orientation_xyzw, dtype=np.float64) for ref, _ in pairs]
    est_quats = [_quat_multiply(align_q, np.asarray(est.orientation_xyzw, dtype=np.float64)) for _, est in pairs]
    rotation_errors = np.asarray([_quat_angle(a, b) for a, b in zip(ref_quats, est_quats)], dtype=np.float64)
    rpe_translation: list[float] = []
    rpe_rotation: list[float] = []
    for i in range(0, len(pairs) - rpe_delta_samples):
        j = i + rpe_delta_samples
        ref_i, ref_j = pairs[i][0], pairs[j][0]
        est_rel_world = aligned_positions[j] - aligned_positions[i]
        ref_rel_world = np.asarray(ref_j.position_m) - np.asarray(ref_i.position_m)
        ref_i_rotation, est_i_rotation = _quat_to_matrix(ref_quats[i]), _quat_to_matrix(est_quats[i])
        ref_rel_translation = ref_i_rotation.T @ ref_rel_world
        est_rel_translation = est_i_rotation.T @ est_rel_world
        rpe_translation.append(float(np.linalg.norm(est_rel_translation - ref_rel_translation)))
        ref_rel_q = _quat_multiply(_quat_conjugate(ref_quats[i]), ref_quats[j])
        est_rel_q = _quat_multiply(_quat_conjugate(est_quats[i]), est_quats[j])
        rpe_rotation.append(_quat_angle(ref_rel_q, est_rel_q))
    warning = None
    if alignment is AlignmentMode.SIM3:
        warning = "SIM3 scale alignment removes scale error; do not report these metrics as metric-scale accuracy."
    protocol = {
        "metric_version": "oranthra.trajectory_eval.v1",
        "alignment": alignment.value,
        "timestamp_tolerance_ns": timestamp_tolerance_ns,
        "rpe_delta_samples": rpe_delta_samples,
        "accepted_tracking_states": sorted(state.value for state in states),
        "timestamp_matching": "order_preserving_nearest_v1",
        "translation_error": "euclidean_m",
        "rotation_error": "quaternion_geodesic_rad",
    }
    protocol_sha = hashlib.sha256(json.dumps(protocol, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return TrajectoryMetrics(
        reference_trajectory_id=reference.trajectory_id,
        estimated_trajectory_id=estimated.trajectory_id,
        reference_provider_id=reference.provider_id,
        estimated_provider_id=estimated.provider_id,
        dataset_id=reference.dataset_id,
        alignment=alignment,
        alignment_scale=float(scale),
        matched_pose_count=len(pairs),
        excluded_estimated_count=excluded_estimated,
        unmatched_estimated_count=unmatched_estimated,
        unmatched_reference_count=unmatched_reference,
        timestamp_tolerance_ns=timestamp_tolerance_ns,
        rpe_delta_samples=rpe_delta_samples,
        translation_ate_rmse_m=float(math.sqrt(float(np.mean(position_errors ** 2)))),
        translation_ate_median_m=float(np.median(position_errors)),
        translation_ate_p95_m=float(np.percentile(position_errors, 95)),
        translation_ate_max_m=float(np.max(position_errors)),
        rotation_ate_rmse_rad=float(math.sqrt(float(np.mean(rotation_errors ** 2)))),
        translation_rpe_rmse_m=(float(math.sqrt(float(np.mean(np.square(rpe_translation))))) if rpe_translation else None),
        rotation_rpe_rmse_rad=(float(math.sqrt(float(np.mean(np.square(rpe_rotation))))) if rpe_rotation else None),
        scale_alignment_warning=warning,
        reference_configuration_sha256=reference.configuration_sha256,
        estimated_configuration_sha256=estimated.configuration_sha256,
        evaluation_protocol_sha256=protocol_sha,
        reference_artifact_sha256=reference.artifact_sha256,
        estimated_artifact_sha256=estimated.artifact_sha256,
    )


def sha256_bytes(data: bytes) -> str:
    """Compute a canonical digest for a manifest or exported trajectory artifact."""
    return hashlib.sha256(data).hexdigest()
