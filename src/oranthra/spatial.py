"""Covariance-aware spatial/gaze reference contracts for SIE and OIS.

All timestamps are already mapped to the host-monotonic domain. This module
does not access cameras/IMUs, run VIO/SLAM, infer instructions, or issue commands.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Sequence

import numpy as np


def _finite_vector(values, size: int, name: str) -> np.ndarray:
    result = np.asarray(values, dtype=np.float64)
    if result.shape != (size,) or not np.isfinite(result).all():
        raise ValueError(f"{name} must be a finite vector of length {size}")
    return result


def _covariance(values, size: int, name: str, *, tolerance: float = 1e-9) -> np.ndarray:
    result = np.asarray(values, dtype=np.float64)
    if result.shape != (size, size) or not np.isfinite(result).all():
        raise ValueError(f"{name} must be a finite {size}x{size} matrix")
    if not np.allclose(result, result.T, atol=1e-8, rtol=1e-8):
        raise ValueError(f"{name} must be symmetric")
    result = 0.5 * (result + result.T)
    eigenvalues = np.linalg.eigvalsh(result)
    if float(eigenvalues.min()) < -tolerance:
        raise ValueError(f"{name} must be positive semidefinite")
    return result


def _skew(vector: np.ndarray) -> np.ndarray:
    x, y, z = vector
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]], dtype=np.float64)


def _unit(vector: np.ndarray, name: str) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    if not math.isfinite(norm) or norm < 1e-12:
        raise ValueError(f"{name} must be non-zero")
    return vector / norm


@dataclass(frozen=True)
class RigidTransform:
    """Rigid transform with a 6x6 pose covariance ordered [translation_m, rotation_rad].

    The pose covariance is expressed in the target frame. The rotation matrix
    maps column vectors from source_frame to target_frame.
    """
    source_frame: str
    target_frame: str
    rotation_3x3: tuple[tuple[float, float, float], ...]
    translation_m: tuple[float, float, float]
    pose_covariance_6x6: tuple[tuple[float, ...], ...]
    calibration_version: str
    valid_from_ns: int = 0
    valid_until_ns: int | None = None

    def __post_init__(self) -> None:
        if not self.source_frame.strip() or not self.target_frame.strip() or not self.calibration_version.strip():
            raise ValueError("source frame, target frame and calibration version are required")
        if self.valid_from_ns < 0 or (self.valid_until_ns is not None and self.valid_until_ns < self.valid_from_ns):
            raise ValueError("transform validity range is invalid")
        rotation = np.asarray(self.rotation_3x3, dtype=np.float64)
        if rotation.shape != (3, 3) or not np.isfinite(rotation).all():
            raise ValueError("rotation_3x3 must be finite and 3x3")
        if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-5, rtol=1e-5):
            raise ValueError("rotation must be orthonormal")
        determinant = float(np.linalg.det(rotation))
        if abs(determinant - 1.0) > 1e-5:
            raise ValueError("rotation must be proper with determinant +1")
        translation = _finite_vector(self.translation_m, 3, "translation_m")
        covariance = _covariance(self.pose_covariance_6x6, 6, "pose_covariance_6x6")
        object.__setattr__(self, "rotation_3x3", tuple(tuple(float(v) for v in row) for row in rotation))
        object.__setattr__(self, "translation_m", tuple(float(v) for v in translation))
        object.__setattr__(self, "pose_covariance_6x6", tuple(tuple(float(v) for v in row) for row in covariance))

    @property
    def rotation(self) -> np.ndarray:
        return np.asarray(self.rotation_3x3, dtype=np.float64)

    @property
    def translation(self) -> np.ndarray:
        return np.asarray(self.translation_m, dtype=np.float64)

    @property
    def pose_covariance(self) -> np.ndarray:
        return np.asarray(self.pose_covariance_6x6, dtype=np.float64)

    def require_valid_at(self, event_time_ns: int) -> None:
        if event_time_ns < self.valid_from_ns:
            raise ValueError("event predates transform calibration")
        if self.valid_until_ns is not None and event_time_ns > self.valid_until_ns:
            raise ValueError("event exceeds transform calibration validity")

    def map_point(self, point_m, covariance_3x3=None) -> tuple[tuple[float, float, float], tuple[tuple[float, ...], ...]]:
        point = _finite_vector(point_m, 3, "point_m")
        input_covariance = np.zeros((3, 3), dtype=np.float64) if covariance_3x3 is None else _covariance(covariance_3x3, 3, "point_covariance_3x3")
        rotated = self.rotation @ point
        mapped = rotated + self.translation
        # First-order covariance propagation for pose perturbation [dt, dtheta].
        jacobian = np.concatenate((np.eye(3), -_skew(rotated)), axis=1)
        output_covariance = self.rotation @ input_covariance @ self.rotation.T + jacobian @ self.pose_covariance @ jacobian.T
        output_covariance = 0.5 * (output_covariance + output_covariance.T)
        return tuple(float(v) for v in mapped), tuple(tuple(float(v) for v in row) for row in output_covariance)

    def map_direction(self, direction) -> tuple[float, float, float]:
        value = _unit(_finite_vector(direction, 3, "direction"), "direction")
        mapped = _unit(self.rotation @ value, "transformed direction")
        return tuple(float(v) for v in mapped)


@dataclass(frozen=True)
class SpatialPointObservation:
    observation_id: str
    source_id: str
    sequence: int
    event_time_ns: int
    timestamp_uncertainty_ns: int
    coordinate_frame: str
    calibration_version: str
    position_m: tuple[float, float, float]
    covariance_3x3: tuple[tuple[float, float, float], ...]
    quality: float = 1.0
    clock_domain: str = "host-monotonic"

    def __post_init__(self) -> None:
        if not self.observation_id or not self.source_id or not self.coordinate_frame or not self.calibration_version:
            raise ValueError("observation/source/frame/calibration IDs are required")
        if self.sequence < 0 or self.event_time_ns < 0 or self.timestamp_uncertainty_ns < 0:
            raise ValueError("sequence and event-time fields must be non-negative")
        if self.clock_domain != "host-monotonic":
            raise ValueError("event time must be explicitly mapped to host-monotonic")
        if not math.isfinite(self.quality) or not 0.0 <= self.quality <= 1.0:
            raise ValueError("quality must be finite and in [0, 1]")
        point = _finite_vector(self.position_m, 3, "position_m")
        covariance = _covariance(self.covariance_3x3, 3, "covariance_3x3")
        object.__setattr__(self, "position_m", tuple(float(v) for v in point))
        object.__setattr__(self, "covariance_3x3", tuple(tuple(float(v) for v in row) for row in covariance))


@dataclass(frozen=True)
class WorldPointObservation:
    observation_id: str
    source_id: str
    sequence: int
    event_time_ns: int
    timestamp_uncertainty_ns: int
    coordinate_frame: str
    input_calibration_version: str
    transform_calibration_version: str
    position_m: tuple[float, float, float]
    covariance_3x3: tuple[tuple[float, float, float], ...]
    quality: float


@dataclass(frozen=True)
class GazeObservation:
    observation_id: str
    source_id: str
    sequence: int
    event_time_ns: int
    timestamp_uncertainty_ns: int
    coordinate_frame: str
    calibration_version: str
    origin_m: tuple[float, float, float]
    direction: tuple[float, float, float]
    origin_covariance_3x3: tuple[tuple[float, float, float], ...]
    angular_uncertainty_rad: float
    quality: float = 1.0
    clock_domain: str = "host-monotonic"

    def __post_init__(self) -> None:
        if not self.observation_id or not self.source_id or not self.coordinate_frame or not self.calibration_version:
            raise ValueError("observation/source/frame/calibration IDs are required")
        if self.sequence < 0 or self.event_time_ns < 0 or self.timestamp_uncertainty_ns < 0:
            raise ValueError("sequence and event-time fields must be non-negative")
        if self.clock_domain != "host-monotonic":
            raise ValueError("gaze event time must be mapped to host-monotonic")
        if not math.isfinite(self.angular_uncertainty_rad) or self.angular_uncertainty_rad <= 0:
            raise ValueError("angular uncertainty must be finite and positive")
        if not math.isfinite(self.quality) or not 0.0 <= self.quality <= 1.0:
            raise ValueError("quality must be finite and in [0, 1]")
        origin = _finite_vector(self.origin_m, 3, "origin_m")
        direction = _unit(_finite_vector(self.direction, 3, "direction"), "direction")
        covariance = _covariance(self.origin_covariance_3x3, 3, "origin_covariance_3x3")
        object.__setattr__(self, "origin_m", tuple(float(v) for v in origin))
        object.__setattr__(self, "direction", tuple(float(v) for v in direction))
        object.__setattr__(self, "origin_covariance_3x3", tuple(tuple(float(v) for v in row) for row in covariance))


@dataclass(frozen=True)
class WorldGazeObservation:
    observation_id: str
    source_id: str
    event_time_ns: int
    timestamp_uncertainty_ns: int
    coordinate_frame: str
    sensor_calibration_version: str
    transform_calibration_version: str
    origin_m: tuple[float, float, float]
    direction: tuple[float, float, float]
    origin_covariance_3x3: tuple[tuple[float, float, float], ...]
    angular_uncertainty_rad: float
    quality: float


    def __post_init__(self) -> None:
        if not self.observation_id or not self.source_id or not self.coordinate_frame:
            raise ValueError("observation ID, source ID and coordinate frame are required")
        if not self.sensor_calibration_version or not self.transform_calibration_version:
            raise ValueError("sensor and transform calibration versions are required")
        if self.event_time_ns < 0 or self.timestamp_uncertainty_ns < 0:
            raise ValueError("event time and timestamp uncertainty must be non-negative")
        if not math.isfinite(self.angular_uncertainty_rad) or self.angular_uncertainty_rad <= 0:
            raise ValueError("angular uncertainty must be finite and positive")
        if not math.isfinite(self.quality) or not 0.0 <= self.quality <= 1.0:
            raise ValueError("quality must be finite and in [0, 1]")
        origin = _finite_vector(self.origin_m, 3, "origin_m")
        direction = _unit(_finite_vector(self.direction, 3, "direction"), "direction")
        covariance = _covariance(self.origin_covariance_3x3, 3, "origin_covariance_3x3")
        object.__setattr__(self, "origin_m", tuple(float(v) for v in origin))
        object.__setattr__(self, "direction", tuple(float(v) for v in direction))
        object.__setattr__(self, "origin_covariance_3x3", tuple(tuple(float(v) for v in row) for row in covariance))


class SpatialStatus(str, Enum):
    ACCEPTED = "accepted"
    INVALID_FRAME = "invalid_frame"
    STALE_CALIBRATION = "stale_calibration"


class GazeFusionStatus(str, Enum):
    FUSED = "fused"
    INSUFFICIENT = "insufficient"
    TEMPORAL_MISMATCH = "temporal_mismatch"
    DIRECTION_CONFLICT = "direction_conflict"


@dataclass(frozen=True)
class SpatialResult:
    status: SpatialStatus
    observation: WorldPointObservation | None = None
    detail: str = ""


@dataclass(frozen=True)
class GazeTransformResult:
    status: SpatialStatus
    observation: WorldGazeObservation | None = None
    detail: str = ""


class SpatialTrackingEngine:
    """Transforms typed SIE points and OIS gaze rays into a calibrated world frame."""

    def transform_point(self, observation: SpatialPointObservation, transform: RigidTransform) -> SpatialResult:
        if observation.coordinate_frame != transform.source_frame:
            return SpatialResult(SpatialStatus.INVALID_FRAME, detail="point frame does not match transform source")
        try:
            transform.require_valid_at(observation.event_time_ns)
        except ValueError as exc:
            return SpatialResult(SpatialStatus.STALE_CALIBRATION, detail=str(exc))
        point, covariance = transform.map_point(observation.position_m, observation.covariance_3x3)
        result = WorldPointObservation(
            observation.observation_id, observation.source_id, observation.sequence,
            observation.event_time_ns, observation.timestamp_uncertainty_ns,
            transform.target_frame, observation.calibration_version,
            transform.calibration_version, point, covariance, observation.quality,
        )
        return SpatialResult(SpatialStatus.ACCEPTED, result)

    def transform_gaze(self, observation: GazeObservation, transform: RigidTransform) -> GazeTransformResult:
        if observation.coordinate_frame != transform.source_frame:
            return GazeTransformResult(SpatialStatus.INVALID_FRAME, detail="gaze frame does not match transform source")
        try:
            transform.require_valid_at(observation.event_time_ns)
        except ValueError as exc:
            return GazeTransformResult(SpatialStatus.STALE_CALIBRATION, detail=str(exc))
        origin, covariance = transform.map_point(observation.origin_m, observation.origin_covariance_3x3)
        direction = transform.map_direction(observation.direction)
        orientation_covariance = transform.pose_covariance[3:, 3:]
        orientation_variance = max(0.0, float(np.trace(orientation_covariance)) / 3.0)
        angular_uncertainty = math.sqrt(observation.angular_uncertainty_rad**2 + orientation_variance)
        result = WorldGazeObservation(
            observation.observation_id, observation.source_id, observation.event_time_ns,
            observation.timestamp_uncertainty_ns, transform.target_frame,
            observation.calibration_version, transform.calibration_version,
            origin, direction, covariance, angular_uncertainty, observation.quality,
        )
        return GazeTransformResult(SpatialStatus.ACCEPTED, result)


@dataclass(frozen=True)
class GazeFusionResult:
    status: GazeFusionStatus
    event_time_ns: int | None = None
    timestamp_uncertainty_ns: int | None = None
    coordinate_frame: str | None = None
    origin_m: tuple[float, float, float] | None = None
    origin_covariance_3x3: tuple[tuple[float, float, float], ...] | None = None
    direction: tuple[float, float, float] | None = None
    angular_uncertainty_rad: float | None = None
    quality: float = 0.0
    sources: tuple[str, ...] = ()
    detail: str = ""


class GazeFusion:
    """Quality/uncertainty weighted fusion with explicit temporal and angular gates."""

    def __init__(
        self,
        *,
        max_time_skew_ns: int = 8_000_000,
        max_direction_disagreement_rad: float = math.radians(12.0),
        minimum_angular_sigma_rad: float = math.radians(0.1),
        minimum_position_variance_m2: float = 1e-8,
    ) -> None:
        if max_time_skew_ns < 0 or not 0 < max_direction_disagreement_rad < math.pi:
            raise ValueError("invalid temporal or angular fusion gate")
        if minimum_angular_sigma_rad <= 0 or minimum_position_variance_m2 <= 0:
            raise ValueError("fusion variance floors must be positive")
        self.max_time_skew_ns = int(max_time_skew_ns)
        self.max_direction_disagreement_rad = float(max_direction_disagreement_rad)
        self.minimum_angular_sigma_rad = float(minimum_angular_sigma_rad)
        self.minimum_position_variance_m2 = float(minimum_position_variance_m2)

    def fuse(self, observations: Sequence[WorldGazeObservation]) -> GazeFusionResult:
        items = tuple(observations)
        if len(items) < 2:
            return GazeFusionResult(GazeFusionStatus.INSUFFICIENT, detail="at least two gaze observations are required")
        frames = {item.coordinate_frame for item in items}
        if len(frames) != 1:
            return GazeFusionResult(GazeFusionStatus.DIRECTION_CONFLICT, detail="gaze observations must share a world frame")
        earliest_upper = max(item.event_time_ns - item.timestamp_uncertainty_ns for item in items)
        latest_lower = min(item.event_time_ns + item.timestamp_uncertainty_ns for item in items)
        if earliest_upper > latest_lower + self.max_time_skew_ns:
            return GazeFusionResult(GazeFusionStatus.TEMPORAL_MISMATCH, detail="gaze time intervals exceed fusion window")
        directions = [_unit(_finite_vector(item.direction, 3, "direction"), "direction") for item in items]
        cos_gate = math.cos(self.max_direction_disagreement_rad)
        for i in range(len(directions)):
            for j in range(i + 1, len(directions)):
                dot = float(np.clip(np.dot(directions[i], directions[j]), -1.0, 1.0))
                if dot < cos_gate:
                    return GazeFusionResult(GazeFusionStatus.DIRECTION_CONFLICT, detail="gaze directions disagree beyond angular gate")

        angular_weights = []
        for item in items:
            sigma = max(item.angular_uncertainty_rad, self.minimum_angular_sigma_rad)
            angular_weights.append(item.quality / (sigma * sigma))
        total_angular_weight = sum(angular_weights)
        if total_angular_weight <= 0:
            return GazeFusionResult(GazeFusionStatus.INSUFFICIENT, detail="all gaze observations have zero quality")
        fused_direction = _unit(sum(weight * direction for weight, direction in zip(angular_weights, directions)), "fused direction")

        information = np.zeros((3, 3), dtype=np.float64)
        information_vector = np.zeros(3, dtype=np.float64)
        quality_weight_sum = 0.0
        for item in items:
            quality = max(item.quality, 1e-6)
            covariance = _covariance(item.origin_covariance_3x3, 3, "origin_covariance_3x3")
            covariance = covariance + np.eye(3) * self.minimum_position_variance_m2
            precision = quality * np.linalg.inv(covariance)
            information += precision
            information_vector += precision @ np.asarray(item.origin_m, dtype=np.float64)
            quality_weight_sum += item.quality
        try:
            fused_covariance = np.linalg.inv(information)
        except np.linalg.LinAlgError:
            return GazeFusionResult(GazeFusionStatus.INSUFFICIENT, detail="origin information matrix is singular")
        fused_covariance = 0.5 * (fused_covariance + fused_covariance.T)
        fused_origin = fused_covariance @ information_vector
        weighted_time = round(sum(w * x.event_time_ns for w, x in zip(angular_weights, items)) / total_angular_weight)
        time_uncertainty = max(x.timestamp_uncertainty_ns for x in items) + max(x.event_time_ns for x in items) - min(x.event_time_ns for x in items)
        return GazeFusionResult(
            GazeFusionStatus.FUSED, weighted_time, time_uncertainty, next(iter(frames)),
            tuple(float(v) for v in fused_origin),
            tuple(tuple(float(v) for v in row) for row in fused_covariance),
            tuple(float(v) for v in fused_direction),
            math.sqrt(1.0 / total_angular_weight),
            quality_weight_sum / len(items),
            tuple(x.source_id for x in items),
        )
