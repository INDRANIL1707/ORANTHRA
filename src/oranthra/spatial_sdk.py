"""ORANTHRA spatial SDK contracts and optional OpenUSD/SLAM adapters.

The core contracts intentionally have no native OpenUSD, ORB-SLAM3 or
VINS-Fusion dependency. Engine adapters normalize external output into an
explicit coordinate/time/provenance contract; they do not launch or embed the
external engines. OpenUSD support is optional and imported only on demand.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Any, Mapping, Protocol, Sequence

import numpy as np

JsonScalar = str | int | float | bool | None
JsonValue = JsonScalar | list["JsonValue"] | dict[str, "JsonValue"]
Matrix4 = tuple[tuple[float, float, float, float], ...]
Covariance6 = tuple[tuple[float, float, float, float, float, float], ...]


def _required_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _non_negative_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _json_copy(value: Any) -> JsonValue:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("JSON numeric values must be finite")
        return value
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("JSON object keys must be strings")
        return {key: _json_copy(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_copy(item) for item in value]
    raise ValueError(f"unsupported JSON value type: {type(value).__name__}")


def _freeze_json(value: JsonValue) -> Any:
    if isinstance(value, dict):
        from types import MappingProxyType
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json(item) for item in value)
    return value


def _finite_matrix4(value: Sequence[Sequence[float]]) -> Matrix4:
    if len(value) != 4 or any(len(row) != 4 for row in value):
        raise ValueError("local_transform_4x4 must be a 4x4 matrix")
    rows = tuple(tuple(float(item) for item in row) for row in value)
    if not all(math.isfinite(item) for row in rows for item in row):
        raise ValueError("local_transform_4x4 values must be finite")
    if any(abs(rows[3][i] - expected) > 1e-8 for i, expected in enumerate((0.0, 0.0, 0.0, 1.0))):
        raise ValueError("local_transform_4x4 must use column-vector homogeneous convention")
    return rows  # type: ignore[return-value]


def _determinant(matrix: list[list[float]]) -> float:
    """Small dense determinant used only for validating a 6x6 covariance."""
    a = [row[:] for row in matrix]
    n = len(a)
    sign = 1.0
    det = 1.0
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-14:
            return 0.0
        if pivot != col:
            a[col], a[pivot] = a[pivot], a[col]
            sign *= -1.0
        p = a[col][col]
        det *= p
        for row in range(col + 1, n):
            factor = a[row][col] / p
            for j in range(col + 1, n):
                a[row][j] -= factor * a[col][j]
    return sign * det


def _covariance6(value: Sequence[Sequence[float]]) -> Covariance6:
    if len(value) != 6 or any(len(row) != 6 for row in value):
        raise ValueError("covariance_6x6 must be a 6x6 matrix")
    matrix = [[float(item) for item in row] for row in value]
    if not all(math.isfinite(item) for row in matrix for item in row):
        raise ValueError("covariance_6x6 values must be finite")
    for i in range(6):
        for j in range(i + 1, 6):
            if abs(matrix[i][j] - matrix[j][i]) > 1e-8:
                raise ValueError("covariance_6x6 must be symmetric")
    # A covariance is positive-semidefinite iff all principal minors are >= 0.
    # There are only 63 non-empty principal submatrices for a 6x6 matrix.
    for mask in range(1, 1 << 6):
        indices = [i for i in range(6) if mask & (1 << i)]
        principal = [[matrix[i][j] for j in indices] for i in indices]
        if _determinant(principal) < -1e-8:
            raise ValueError("covariance_6x6 must be positive semidefinite")
    return tuple(tuple(row) for row in matrix)  # type: ignore[return-value]


class UpAxis(str, Enum):
    Y = "Y"
    Z = "Z"


class Handedness(str, Enum):
    RIGHT = "right"
    LEFT = "left"


class TrackingState(str, Enum):
    INITIALIZING = "initializing"
    TRACKING = "tracking"
    DEGRADED = "degraded"
    LOST = "lost"


class ScaleStatus(str, Enum):
    METRIC = "metric"
    UNOBSERVABLE = "unobservable"
    UNVERIFIED = "unverified"


@dataclass(frozen=True)
class SceneNode:
    """A scene-graph node with a local-to-parent homogeneous transform.

    Matrix convention is row-indexed storage acting on column vectors; native
    USD row-vector matrices are transposed by OpenUSDSceneAdapter.
    Coordinates retain the USD stage's native axis and unit metadata.
    """
    path: str
    parent_path: str | None
    type_name: str
    local_transform_4x4: Matrix4
    attributes: Mapping[str, Any] = field(default_factory=dict)
    source_ref: str | None = None

    def __post_init__(self) -> None:
        _required_text(self.path, "path")
        _required_text(self.type_name, "type_name")
        if not self.path.startswith("/") or (self.path != "/" and self.path.endswith("/")):
            raise ValueError("path must be an absolute scene path")
        if self.parent_path is not None and not self.parent_path.startswith("/"):
            raise ValueError("parent_path must be absolute when provided")
        if self.path == "/" and self.parent_path is not None:
            raise ValueError("scene root must not have a parent")
        if self.source_ref is not None:
            _required_text(self.source_ref, "source_ref")
        object.__setattr__(self, "local_transform_4x4", _finite_matrix4(self.local_transform_4x4))
        copied = _json_copy(dict(self.attributes))
        assert isinstance(copied, dict)
        object.__setattr__(self, "attributes", _freeze_json(copied))


@dataclass(frozen=True)
class SceneSnapshot:
    """Bounded, provenance-aware snapshot of a USD-like scene graph."""
    scene_id: str
    stage_identifier: str
    source_ref: str
    captured_at_ns: int
    timestamp_uncertainty_ns: int
    up_axis: UpAxis
    handedness: Handedness
    meters_per_unit: float
    nodes: tuple[SceneNode, ...]
    max_nodes: int = 100_000

    def __post_init__(self) -> None:
        for name in ("scene_id", "stage_identifier", "source_ref"):
            _required_text(getattr(self, name), name)
        _non_negative_int(self.captured_at_ns, "captured_at_ns")
        _non_negative_int(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        if not isinstance(self.up_axis, UpAxis) or not isinstance(self.handedness, Handedness):
            raise ValueError("up_axis and handedness must use declared enum values")
        if isinstance(self.meters_per_unit, bool) or not math.isfinite(float(self.meters_per_unit)) or self.meters_per_unit <= 0:
            raise ValueError("meters_per_unit must be finite and positive")
        if self.max_nodes < 1 or len(self.nodes) > self.max_nodes:
            raise ValueError("scene snapshot exceeds max_nodes")
        object.__setattr__(self, "nodes", tuple(self.nodes))
        by_path = {node.path: node for node in self.nodes}
        if len(by_path) != len(self.nodes):
            raise ValueError("scene node paths must be unique")
        for node in self.nodes:
            if node.path == "/":
                continue
            expected_parent = node.path.rsplit("/", 1)[0] or "/"
            if node.parent_path != expected_parent:
                raise ValueError("parent_path must be the direct parent of path")
            if expected_parent != "/" and expected_parent not in by_path:
                raise ValueError(f"missing parent node {expected_parent!r} for {node.path!r}")

    def world_transform(self, path: str) -> Matrix4:
        """Compose this snapshot's local-to-parent chain into a world transform.

        The result follows the SDK's column-vector convention and is valid at
        the snapshot's capture time; it is not a live USD query.
        """
        _required_text(path, "path")
        by_path = {node.path: node for node in self.nodes}
        if path != "/" and path not in by_path:
            raise KeyError(f"scene path not found: {path}")
        chain: list[np.ndarray] = []
        current: str | None = path
        while current is not None:
            if current == "/":
                if current in by_path:
                    chain.append(np.asarray(by_path[current].local_transform_4x4, dtype=np.float64))
                break
            node = by_path.get(current)
            if node is None:
                raise ValueError(f"scene transform chain is missing {current!r}")
            chain.append(np.asarray(node.local_transform_4x4, dtype=np.float64))
            current = node.parent_path
        composed = np.eye(4, dtype=np.float64)
        for local in reversed(chain):
            composed = composed @ local
        return tuple(tuple(float(value) for value in row) for row in composed)  # type: ignore[return-value]

    def world_transform_meters(self, path: str) -> Matrix4:
        """Return a world transform with translation converted to metres.

        Rotation and dimensionless scale remain unchanged. Raw stage-unit
        coordinates are still available through world_transform(path).
        """
        matrix = np.asarray(self.world_transform(path), dtype=np.float64)
        matrix[:3, 3] *= self.meters_per_unit
        return tuple(tuple(float(value) for value in row) for row in matrix)  # type: ignore[return-value]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "scene_id": self.scene_id,
            "stage_identifier": self.stage_identifier,
            "source_ref": self.source_ref,
            "captured_at_ns": self.captured_at_ns,
            "timestamp_uncertainty_ns": self.timestamp_uncertainty_ns,
            "up_axis": self.up_axis.value,
            "handedness": self.handedness.value,
            "meters_per_unit": self.meters_per_unit,
            "matrix_convention": "column-vector-local-to-parent",
            "nodes": [
                {
                    "path": node.path,
                    "parent_path": node.parent_path,
                    "type_name": node.type_name,
                    "local_transform_4x4": [list(row) for row in node.local_transform_4x4],
                    "attributes": _json_copy(node.attributes),
                    "source_ref": node.source_ref,
                }
                for node in self.nodes
            ],
        }


@dataclass(frozen=True)
class LocalizationEstimate:
    """Normalized pose produced by a localization provider.

    Quaternion order is x,y,z,w and maps body_frame into world_frame. Translation
    is expressed in metres. A provider must explicitly identify whether scale is
    metric, unobservable, or not yet verified. Covariance order is
    [x,y,z,rotation_x,rotation_y,rotation_z], with translation in metres and
    rotation in radians.
    """
    provider_id: str
    timestamp_ns: int
    timestamp_uncertainty_ns: int
    world_frame: str
    body_frame: str
    position_m: tuple[float, float, float]
    orientation_xyzw: tuple[float, float, float, float]
    covariance_6x6: Covariance6
    tracking_state: TrackingState
    scale_status: ScaleStatus
    calibration_epoch: str
    map_id: str
    source_event_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("provider_id", "world_frame", "body_frame", "calibration_epoch", "map_id"):
            _required_text(getattr(self, name), name)
        if self.world_frame == self.body_frame:
            raise ValueError("world_frame and body_frame must be distinct")
        _non_negative_int(self.timestamp_ns, "timestamp_ns")
        _non_negative_int(self.timestamp_uncertainty_ns, "timestamp_uncertainty_ns")
        position = tuple(float(value) for value in self.position_m)
        quaternion = tuple(float(value) for value in self.orientation_xyzw)
        if len(position) != 3 or not all(math.isfinite(value) for value in position):
            raise ValueError("position_m must contain three finite values")
        if len(quaternion) != 4 or not all(math.isfinite(value) for value in quaternion):
            raise ValueError("orientation_xyzw must contain four finite values")
        norm = math.sqrt(sum(value * value for value in quaternion))
        if abs(norm - 1.0) > 1e-4:
            raise ValueError("orientation_xyzw must be a unit quaternion")
        if not isinstance(self.tracking_state, TrackingState) or not isinstance(self.scale_status, ScaleStatus):
            raise ValueError("tracking_state and scale_status must use declared enum values")
        events = tuple(self.source_event_ids)
        if not events or any(not isinstance(item, str) or not item.strip() for item in events):
            raise ValueError("source_event_ids must contain at least one non-empty event reference")
        object.__setattr__(self, "position_m", position)
        object.__setattr__(self, "orientation_xyzw", quaternion)
        object.__setattr__(self, "covariance_6x6", _covariance6(self.covariance_6x6))
        object.__setattr__(self, "source_event_ids", events)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "provider_id": self.provider_id,
            "timestamp_ns": self.timestamp_ns,
            "timestamp_uncertainty_ns": self.timestamp_uncertainty_ns,
            "world_frame": self.world_frame,
            "body_frame": self.body_frame,
            "position_m": list(self.position_m),
            "orientation_xyzw": list(self.orientation_xyzw),
            "covariance_6x6": [list(row) for row in self.covariance_6x6],
            "tracking_state": self.tracking_state.value,
            "scale_status": self.scale_status.value,
            "calibration_epoch": self.calibration_epoch,
            "map_id": self.map_id,
            "source_event_ids": list(self.source_event_ids),
        }


class LocalizationProvider(Protocol):
    """Structural interface implemented by native-process or IPC adapters."""
    provider_id: str

    def adapt(self, output: Mapping[str, Any]) -> LocalizationEstimate: ...


class MappingSLAMAdapter:
    """Normalize a documented mapping emitted by an external SLAM/VIO bridge.

    This adapter does not import or execute the native engine. A separate process,
    ROS bridge or application adapter must produce the mapping accepted here.
    """
    provider_id = "abstract-slam"

    def adapt(self, output: Mapping[str, Any]) -> LocalizationEstimate:
        if not isinstance(output, Mapping):
            raise ValueError("provider output must be a mapping")
        reported = output.get("provider_id")
        if reported is not None and reported != self.provider_id:
            raise ValueError(f"provider_id mismatch: expected {self.provider_id!r}")
        try:
            try:
                tracking_state = TrackingState(output["tracking_state"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("tracking_state must be a declared tracking state") from exc
            try:
                scale_status = ScaleStatus(output["scale_status"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("scale_status must be a declared scale status") from exc
            return LocalizationEstimate(
                provider_id=self.provider_id,
                timestamp_ns=output["timestamp_ns"],
                timestamp_uncertainty_ns=output["timestamp_uncertainty_ns"],
                world_frame=output["world_frame"],
                body_frame=output["body_frame"],
                position_m=tuple(output["position_m"]),
                orientation_xyzw=tuple(output["orientation_xyzw"]),
                covariance_6x6=tuple(tuple(row) for row in output["covariance_6x6"]),
                tracking_state=tracking_state,
                scale_status=scale_status,
                calibration_epoch=output["calibration_epoch"],
                map_id=output["map_id"],
                source_event_ids=tuple(output["source_event_ids"]),
            )
        except KeyError as exc:
            raise ValueError(f"missing provider output field: {exc.args[0]}") from exc
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid {self.provider_id} output: {exc}") from exc


class ORBSLAM3Adapter(MappingSLAMAdapter):
    """Contract adapter for a separate ORB-SLAM3 process/bridge."""
    provider_id = "orb_slam3"


class VINSFusionAdapter(MappingSLAMAdapter):
    """Contract adapter for a separate VINS-Fusion process/bridge."""
    provider_id = "vins_fusion"


class OpenUSDSceneAdapter:
    """Optional OpenUSD stage traversal into an immutable SDK scene snapshot."""

    @staticmethod
    def _matrix_to_column_vector(matrix: Any) -> Matrix4:
        """Transpose a USD row-vector matrix into the SDK column-vector convention."""
        # GfMatrix4d supports matrix[row][column]. A tuple-returning compatibility
        # shim is accepted for tests and alternate bindings, but never guessed from
        # translation values: the documented adapter contract is always USD-native.
        if isinstance(matrix, tuple) and len(matrix) == 2 and hasattr(matrix[0], "__getitem__"):
            matrix = matrix[0]
        values = tuple(tuple(float(matrix[row][column]) for column in range(4)) for row in range(4))
        transposed = tuple(tuple(values[column][row] for column in range(4)) for row in range(4))
        return _finite_matrix4(transposed)

    @classmethod
    def from_stage(
        cls,
        stage: Any,
        *,
        scene_id: str,
        source_ref: str,
        captured_at_ns: int,
        timestamp_uncertainty_ns: int = 0,
        attribute_allowlist: Sequence[str] = (),
        max_nodes: int = 100_000,
    ) -> SceneSnapshot:
        """Capture composed prims; pxr is required only when this is called."""
        try:
            from pxr import UsdGeom  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("OpenUSD Python bindings are optional; install pxr to traverse a live stage") from exc
        if stage is None or not hasattr(stage, "Traverse"):
            raise ValueError("stage must be a valid Usd.Stage-like object")
        if max_nodes < 1:
            raise ValueError("max_nodes must be positive")
        root_layer = stage.GetRootLayer()
        identifier = str(getattr(root_layer, "identifier", ""))
        if not identifier:
            identifier = str(getattr(root_layer, "realPath", "unknown-stage"))
        up_token = str(UsdGeom.GetStageUpAxis(stage))
        up_axis = UpAxis(up_token[-1] if up_token.endswith(("Y", "Z")) else up_token)
        meters_per_unit = float(UsdGeom.GetStageMetersPerUnit(stage))
        allowlist = frozenset(attribute_allowlist)
        nodes: list[SceneNode] = []
        for prim in stage.Traverse():
            if len(nodes) >= max_nodes:
                raise ValueError("OpenUSD stage exceeds max_nodes; no partial snapshot was returned")
            path = str(prim.GetPath())
            parent_path = path.rsplit("/", 1)[0] or "/"
            if path == "/":
                parent_path = None
            type_name = str(prim.GetTypeName()) or "Prim"
            transform = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0),
                         (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))
            xformable = UsdGeom.Xformable(prim)
            if xformable:
                transform = cls._matrix_to_column_vector(xformable.GetLocalTransformation())
            attributes: dict[str, Any] = {}
            for name in allowlist:
                attr = prim.GetAttribute(name)
                if not attr or not attr.IsValid():
                    continue
                value = attr.Get()
                if value is None or isinstance(value, (str, bool, int, float)):
                    attributes[name] = value
                elif isinstance(value, (tuple, list)) and all(item is None or isinstance(item, (str, bool, int, float)) for item in value):
                    attributes[name] = list(value)
            nodes.append(SceneNode(path, parent_path, type_name, transform, attributes, f"usd:{identifier}#{path}"))
        return SceneSnapshot(
            scene_id=scene_id,
            stage_identifier=identifier,
            source_ref=source_ref,
            captured_at_ns=captured_at_ns,
            timestamp_uncertainty_ns=timestamp_uncertainty_ns,
            up_axis=up_axis,
            handedness=Handedness.RIGHT,
            meters_per_unit=meters_per_unit,
            nodes=tuple(nodes),
            max_nodes=max_nodes,
        )

    @classmethod
    def open_file(cls, path: str, **kwargs: Any) -> SceneSnapshot:
        """Open a local USD file, without making file access a core dependency."""
        try:
            from pxr import Usd  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("OpenUSD Python bindings are optional; install pxr to open a stage") from exc
        stage = Usd.Stage.Open(path)
        if stage is None:
            raise ValueError(f"OpenUSD could not open stage: {path}")
        return cls.from_stage(stage, **kwargs)
