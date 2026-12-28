"""Spatial runtime joining scene semantics, localization and optical admission.

Scene geometry is not world truth until a versioned registration binds it to
a world frame. A gaze ray does not become a selected object without an
explicit OIS/SIE association result. Optical presentation remains a separate
deterministic admission step and never actuates the ODE.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

import numpy as np

from .presentation_admission import (
    OpticalStateReport,
    PresentationDecision,
    PresentationPlan,
    assess_presentation,
)
from .spatial_sdk import (
    LocalizationEstimate,
    ScaleStatus,
    SceneSnapshot,
    TrackingState,
)


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty")


def _uint(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _rigid_transform(values: Sequence[Sequence[float]], name: str) -> tuple[tuple[float, ...], ...]:
    matrix = np.asarray(values, dtype=np.float64)
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise ValueError(f"{name} must be a finite 4x4 matrix")
    if not np.allclose(matrix[3], np.array([0.0, 0.0, 0.0, 1.0]), atol=1e-8):
        raise ValueError(f"{name} must be an affine homogeneous transform")
    rotation = matrix[:3, :3]
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-5, rtol=1e-5):
        raise ValueError(f"{name} rotation must be orthonormal")
    if abs(float(np.linalg.det(rotation)) - 1.0) > 1e-5:
        raise ValueError(f"{name} rotation must be proper")
    return tuple(tuple(float(x) for x in row) for row in matrix)


def _covariance6(values: Sequence[Sequence[float]], name: str) -> tuple[tuple[float, ...], ...]:
    matrix = np.asarray(values, dtype=np.float64)
    if matrix.shape != (6, 6) or not np.isfinite(matrix).all():
        raise ValueError(f"{name} must be a finite 6x6 covariance")
    if not np.allclose(matrix, matrix.T, atol=1e-8, rtol=1e-8):
        raise ValueError(f"{name} must be symmetric")
    if float(np.linalg.eigvalsh(0.5 * (matrix + matrix.T)).min()) < -1e-9:
        raise ValueError(f"{name} must be positive semidefinite")
    return tuple(tuple(float(x) for x in row) for row in 0.5 * (matrix + matrix.T))


def _translation_3sigma_bound(covariance: tuple[tuple[float, ...], ...]) -> float:
    # Conservative norm bound: 3 * sqrt(trace(C_xyz)).
    return 3.0 * math.sqrt(max(0.0, sum(covariance[i][i] for i in range(3))))


@dataclass(frozen=True)
class SpatialSceneRegistration:
    """Explicit mapping from a scene's metric stage frame into a world frame."""

    registration_id: str
    scene: SceneSnapshot
    world_frame_id: str
    calibration_ref: str
    scene_to_world_4x4: tuple[tuple[float, ...], ...]
    covariance_6x6: tuple[tuple[float, ...], ...]
    valid_from_ns: int
    valid_until_ns: int | None = None

    def __post_init__(self) -> None:
        _text(self.registration_id, "registration_id")
        _text(self.world_frame_id, "world_frame_id")
        _text(self.calibration_ref, "calibration_ref")
        if not isinstance(self.scene, SceneSnapshot):
            raise ValueError("scene must be a SceneSnapshot")
        _uint(self.valid_from_ns, "valid_from_ns")
        if self.valid_until_ns is not None:
            _uint(self.valid_until_ns, "valid_until_ns")
            if self.valid_until_ns < self.valid_from_ns:
                raise ValueError("validity interval is invalid")
        object.__setattr__(
            self, "scene_to_world_4x4",
            _rigid_transform(self.scene_to_world_4x4, "scene_to_world_4x4"),
        )
        object.__setattr__(
            self, "covariance_6x6",
            _covariance6(self.covariance_6x6, "registration covariance"),
        )

    def is_valid_at(self, now_ns: int) -> bool:
        _uint(now_ns, "now_ns")
        return (
            now_ns >= self.valid_from_ns
            and (self.valid_until_ns is None or now_ns <= self.valid_until_ns)
        )


@dataclass(frozen=True)
class SpatialTargetBinding:
    """SIE-resolved semantic target bound to a registered scene and world frame."""

    target_id: str
    scene_id: str
    scene_path: str
    world_frame_id: str
    calibration_refs: tuple[str, ...]
    event_time_ns: int
    timestamp_uncertainty_ns: int
    world_transform_4x4: tuple[tuple[float, ...], ...]
    translation_error_upper_bound_m: float
    source_event_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("target_id", "scene_id", "scene_path", "world_frame_id"):
            _text(getattr(self, name), name)
        if not self.calibration_refs or len(set(self.calibration_refs)) != len(self.calibration_refs):
            raise ValueError("calibration_refs must be unique and non-empty")
        _uint(self.event_time_ns, "event_time_ns")
        _uint(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        if not math.isfinite(self.translation_error_upper_bound_m) or self.translation_error_upper_bound_m < 0:
            raise ValueError("translation_error_upper_bound_m must be finite and non-negative")
        if not self.source_event_ids or len(set(self.source_event_ids)) != len(self.source_event_ids):
            raise ValueError("source_event_ids must be unique and non-empty")
        object.__setattr__(
            self, "world_transform_4x4",
            _rigid_transform(self.world_transform_4x4, "world_transform_4x4"),
        )


class SpatialRuntime:
    """Reference spatial service; SLAM/OpenUSD capture occurs in external adapters."""

    def __init__(self, *, max_pose_age_ns: int = 100_000_000) -> None:
        _uint(max_pose_age_ns, "max_pose_age_ns")
        if max_pose_age_ns == 0:
            raise ValueError("max_pose_age_ns must be positive")
        self.max_pose_age_ns = max_pose_age_ns
        self._registration: SpatialSceneRegistration | None = None
        self._pose: LocalizationEstimate | None = None

    @property
    def registration(self) -> SpatialSceneRegistration | None:
        return self._registration

    @property
    def localization(self) -> LocalizationEstimate | None:
        return self._pose

    def register_scene(self, registration: SpatialSceneRegistration) -> None:
        if not isinstance(registration, SpatialSceneRegistration):
            raise ValueError("registration must be SpatialSceneRegistration")
        if self._registration is not None and registration.scene.captured_at_ns < self._registration.scene.captured_at_ns:
            raise ValueError("older scene snapshot cannot replace a newer registration")
        self._registration = registration

    def update_localization(self, pose: LocalizationEstimate) -> None:
        if not isinstance(pose, LocalizationEstimate):
            raise ValueError("pose must be LocalizationEstimate")
        if self._pose is not None and pose.timestamp_ns < self._pose.timestamp_ns:
            raise ValueError("out-of-order localization update")
        self._pose = pose

    def bind_target(
        self,
        *,
        target_id: str,
        scene_path: str,
        event_time_ns: int,
        timestamp_uncertainty_ns: int,
        source_event_ids: tuple[str, ...],
        now_ns: int,
    ) -> SpatialTargetBinding:
        _text(target_id, "target_id")
        _text(scene_path, "scene_path")
        _uint(event_time_ns, "event_time_ns")
        _uint(timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        _uint(now_ns, "now_ns")
        registration = self._registration
        pose = self._pose
        if registration is None or pose is None:
            raise RuntimeError("scene registration and localization are both required")
        if not registration.is_valid_at(now_ns):
            raise RuntimeError("scene registration is not valid at the requested time")
        if pose.tracking_state is not TrackingState.TRACKING:
            raise RuntimeError("world target requires qualified tracking")
        if pose.scale_status is not ScaleStatus.METRIC:
            raise RuntimeError("world target requires a verified metric scale")
        if pose.world_frame != registration.world_frame_id:
            raise RuntimeError("localization and scene registration use different world frames")
        if now_ns < pose.timestamp_ns or now_ns - pose.timestamp_ns > self.max_pose_age_ns:
            raise RuntimeError("localization pose is stale or from the future")
        if abs(event_time_ns - pose.timestamp_ns) > self.max_pose_age_ns + timestamp_uncertainty_ns + pose.timestamp_uncertainty_ns:
            raise RuntimeError("target evidence and localization are not time-compatible")

        # The SDK computes stage-local-to-root transforms in metres. The explicit
        # registration then maps that result into the runtime's world frame.
        scene_transform = np.asarray(registration.scene.world_transform_meters(scene_path), dtype=np.float64)
        registration_transform = np.asarray(registration.scene_to_world_4x4, dtype=np.float64)
        world_transform = registration_transform @ scene_transform

        # Do not assume independent errors. Sum conservative 3-sigma translation
        # bounds using the triangle inequality rather than covariance addition.
        registration_bound = _translation_3sigma_bound(registration.covariance_6x6)
        pose_bound = _translation_3sigma_bound(pose.covariance_6x6)
        error_bound = registration_bound + pose_bound

        return SpatialTargetBinding(
            target_id=target_id,
            scene_id=registration.scene.scene_id,
            scene_path=scene_path,
            world_frame_id=registration.world_frame_id,
            calibration_refs=(registration.calibration_ref, pose.calibration_epoch),
            event_time_ns=event_time_ns,
            timestamp_uncertainty_ns=timestamp_uncertainty_ns + pose.timestamp_uncertainty_ns,
            world_transform_4x4=tuple(tuple(float(x) for x in row) for row in world_transform),
            translation_error_upper_bound_m=error_bound,
            source_event_ids=tuple(source_event_ids),
        )

    @staticmethod
    def admit_presentation(
        plan: PresentationPlan,
        optical_state: OpticalStateReport,
        *,
        now_ns: int,
    ) -> PresentationDecision:
        """Check ODE/OIS physical state; never commands the display source."""
        return assess_presentation(plan, optical_state, now_ns=now_ns)
