"""Typed data-plane buffer leases and transfer planning for ORANTHRA.

Only descriptors and opaque storage handles cross the control plane. This
module does not expose process pointers, DMA addresses or raw sensor contents.
Actual allocation, import/export, cache fences and streaming are platform
provider responsibilities.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Mapping

from .compute_fabric import ComputeNodeProfile, MemoryDomain, MemoryPoolProfile
from .os_layer import PrivacyClass
from .system_fabric import ConnectivityPlane, NodeDescriptor, Route, RouteStatus, SystemFabric


_PRIVACY_RANK = {
    PrivacyClass.PUBLIC: 0, PrivacyClass.PERSONAL: 1,
    PrivacyClass.SENSITIVE: 2, PrivacyClass.BIOMETRIC: 3,
    PrivacyClass.SAFETY_CRITICAL: 4,
}


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty")


def _uint(value: int, name: str, *, positive: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (1 if positive else 0):
        raise ValueError(f"{name} must be a valid non-negative integer")


def _sha(value: str, name: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(f"{name} must be lowercase SHA-256")


class BufferDataClass(str, Enum):
    RAW_NEURAL = "raw_neural"
    RAW_OCULAR = "raw_ocular"
    RAW_CAMERA = "raw_camera"
    RAW_AUDIO = "raw_audio"
    DERIVED_FEATURE = "derived_feature"
    WORLD_STATE = "world_state"
    SCENE_GEOMETRY = "scene_geometry"
    MODEL_TENSOR = "model_tensor"
    CONTROL_METADATA = "control_metadata"


class BufferAccessMode(str, Enum):
    READ = "read"
    WRITE = "write"
    READ_WRITE = "read_write"


class BufferTransferMode(str, Enum):
    LOCAL_ZERO_COPY = "local_zero_copy"
    LOCAL_COPY = "local_copy"
    NETWORK_STREAM = "network_stream"
    REJECTED = "rejected"


@dataclass(frozen=True)
class ComputeBufferDescriptor:
    buffer_id: str
    producer_node_id: str
    owner_domain: str
    schema_id: str
    format_id: str
    element_type: str
    shape: tuple[int, ...]
    element_size_bytes: int
    size_bytes: int
    data_class: BufferDataClass
    privacy_class: PrivacyClass
    memory_domain: MemoryDomain
    memory_pool_id: str
    secure: bool
    created_at_ns: int
    valid_until_ns: int
    event_time_ns: int
    timestamp_uncertainty_ns: int
    purpose_ref: str
    permission_ref: str
    provenance_ref: str
    calibration_ref: str | None
    content_sha256: str
    storage_handle_ref: str
    export_consent_ref: str | None = None
    export_consent_expires_at_ns: int | None = None

    def __post_init__(self):
        for name in ("buffer_id", "producer_node_id", "owner_domain", "schema_id",
                     "format_id", "element_type", "purpose_ref", "permission_ref",
                     "provenance_ref", "storage_handle_ref", "memory_pool_id"):
            _text(getattr(self, name), name)
        if not isinstance(self.data_class, BufferDataClass):
            raise ValueError("data_class must use BufferDataClass")
        if not isinstance(self.privacy_class, PrivacyClass) or not isinstance(self.memory_domain, MemoryDomain):
            raise ValueError("privacy_class and memory_domain must use declared enums")
        if not isinstance(self.secure, bool):
            raise ValueError("secure must be boolean")
        shape = tuple(self.shape)
        if not shape or any(isinstance(x, bool) or not isinstance(x, int) or x < 1 for x in shape):
            raise ValueError("shape must contain positive integer dimensions")
        object.__setattr__(self, "shape", shape)
        for name in ("element_size_bytes", "size_bytes"):
            _uint(getattr(self, name), name, positive=True)
        element_count = math.prod(shape)
        if element_count * self.element_size_bytes > self.size_bytes:
            raise ValueError("shape and element size exceed declared buffer size")
        for name in ("created_at_ns", "valid_until_ns", "event_time_ns", "timestamp_uncertainty_ns"):
            _uint(getattr(self, name), name, positive=(name == "valid_until_ns"))
        if self.valid_until_ns <= self.created_at_ns:
            raise ValueError("buffer lease expiry must follow creation")
        if self.event_time_ns + self.timestamp_uncertainty_ns > self.created_at_ns:
            raise ValueError("buffer event time cannot be later than its creation time after uncertainty")
        if self.calibration_ref is not None:
            _text(self.calibration_ref, "calibration_ref")
        if self.export_consent_ref is not None:
            _text(self.export_consent_ref, "export_consent_ref")
            _uint(self.export_consent_expires_at_ns if self.export_consent_expires_at_ns is not None else -1,
                  "export_consent_expires_at_ns", positive=True)
        elif self.export_consent_expires_at_ns is not None:
            raise ValueError("export consent expiry without consent reference")
        _sha(self.content_sha256, "content_sha256")

    def is_live_at(self, now_ns: int) -> bool:
        _uint(now_ns, "now_ns")
        return self.created_at_ns <= now_ns < self.valid_until_ns


@dataclass(frozen=True)
class BufferAccessRequest:
    request_id: str
    buffer_id: str
    destination_node_id: str
    access_mode: BufferAccessMode
    expected_schema_id: str
    maximum_privacy_class: PrivacyClass
    required_memory_domain: MemoryDomain | None = None
    required_capability: str | None = None
    max_transfer_p95_ns: int | None = None
    require_secure_memory: bool = False
    allow_sensitive_export: bool = False
    export_consent_ref: str | None = None

    def __post_init__(self):
        for name in ("request_id", "buffer_id", "destination_node_id", "expected_schema_id"):
            _text(getattr(self, name), name)
        if not isinstance(self.access_mode, BufferAccessMode) or not isinstance(self.maximum_privacy_class, PrivacyClass):
            raise ValueError("access_mode and maximum_privacy_class must use declared enums")
        if self.required_memory_domain is not None and not isinstance(self.required_memory_domain, MemoryDomain):
            raise ValueError("required_memory_domain must use MemoryDomain")
        if self.required_capability is not None:
            _text(self.required_capability, "required_capability")
        if self.max_transfer_p95_ns is not None:
            _uint(self.max_transfer_p95_ns, "max_transfer_p95_ns", positive=True)
        for name in ("require_secure_memory", "allow_sensitive_export"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be boolean")
        if self.export_consent_ref is not None:
            _text(self.export_consent_ref, "export_consent_ref")


@dataclass(frozen=True)
class BufferTransferPlan:
    request_id: str
    buffer_id: str
    source_node_id: str
    destination_node_id: str
    mode: BufferTransferMode
    route: Route | None
    destination_memory_pool_id: str | None
    transfer_bytes: int
    privacy_class: PrivacyClass
    valid_until_ns: int
    reason: str


class ComputeBufferRegistry:
    """Metadata/opaque-handle registry; buffer bytes remain in platform memory."""

    def __init__(
        self,
        *,
        descriptor_verifier,
        max_entries: int = 100_000,
    ) -> None:
        _uint(max_entries, "max_entries", positive=True)
        if not callable(descriptor_verifier):
            raise ValueError("trusted buffer descriptor/permission verifier is required")
        self.max_entries = max_entries
        self.descriptor_verifier = descriptor_verifier
        self._buffers: dict[str, ComputeBufferDescriptor] = {}
        self._revoked: set[str] = set()

    def register(self, descriptor: ComputeBufferDescriptor) -> None:
        if not isinstance(descriptor, ComputeBufferDescriptor):
            raise ValueError("descriptor must use ComputeBufferDescriptor")
        if not self.descriptor_verifier(descriptor):
            raise PermissionError("buffer descriptor provenance/permission verification failed")
        if descriptor.buffer_id in self._buffers:
            if self._buffers[descriptor.buffer_id] != descriptor:
                raise ValueError("buffer_id already exists with different descriptor")
            return
        if len(self._buffers) >= self.max_entries:
            raise OverflowError("compute buffer registry is full")
        self._buffers[descriptor.buffer_id] = descriptor
        self._revoked.discard(descriptor.buffer_id)

    def get(self, buffer_id: str) -> ComputeBufferDescriptor:
        _text(buffer_id, "buffer_id")
        if buffer_id in self._revoked:
            raise PermissionError("buffer lease has been revoked")
        return self._buffers[buffer_id]

    def revoke(self, buffer_id: str) -> None:
        _text(buffer_id, "buffer_id")
        if buffer_id not in self._buffers:
            raise KeyError(buffer_id)
        self._revoked.add(buffer_id)


class BufferTransferPlanner:
    RAW_CLASSES = frozenset({
        BufferDataClass.RAW_NEURAL,
        BufferDataClass.RAW_OCULAR,
        BufferDataClass.RAW_CAMERA,
        BufferDataClass.RAW_AUDIO,
    })

    def __init__(
        self,
        *,
        fabric: SystemFabric,
        profiles: Mapping[str, ComputeNodeProfile],
        registry: ComputeBufferRegistry,
    ) -> None:
        if not isinstance(fabric, SystemFabric) or not isinstance(registry, ComputeBufferRegistry):
            raise ValueError("fabric and registry must use declared types")
        self.fabric = fabric
        self.profiles = dict(profiles)
        self.registry = registry

    def plan(self, request: BufferAccessRequest, *, now_ns: int) -> BufferTransferPlan:
        if not isinstance(request, BufferAccessRequest):
            raise ValueError("request must be BufferAccessRequest")
        _uint(now_ns, "now_ns")
        descriptor = self.registry.get(request.buffer_id)
        rejected = lambda reason: BufferTransferPlan(
            request.request_id, descriptor.buffer_id, descriptor.producer_node_id,
            request.destination_node_id, BufferTransferMode.REJECTED, None, None,
            descriptor.size_bytes, descriptor.privacy_class, descriptor.valid_until_ns, reason,
        )
        if not descriptor.is_live_at(now_ns):
            return rejected("buffer lease is expired or future-dated")
        if request.expected_schema_id != descriptor.schema_id:
            return rejected("buffer schema mismatch")
        if request.access_mode is not BufferAccessMode.READ:
            return rejected("v1 transfer planner admits READ imports only; writable outputs require a new producer-owned buffer descriptor")
        if _PRIVACY_RANK[descriptor.privacy_class] > _PRIVACY_RANK[request.maximum_privacy_class]:
            return rejected("request privacy ceiling is below buffer classification")
        source_node = self.fabric.get_node(descriptor.producer_node_id)
        destination_node = self.fabric.get_node(request.destination_node_id)
        if source_node is None or destination_node is None:
            return rejected("source or destination endpoint is not registered")
        if not source_node.is_live_at(now_ns) or not destination_node.is_live_at(now_ns):
            return rejected("source or destination identity/heartbeat is not live")
        source_profile = self.profiles.get(source_node.node_id)
        if source_profile is None or not source_profile.is_fresh_at(now_ns):
            return rejected("buffer producer compute/memory profile is unavailable or stale")
        source_pool = next((pool for pool in source_profile.memory_pools
                            if pool.pool_id == descriptor.memory_pool_id), None)
        if source_pool is None or source_pool.domain is not descriptor.memory_domain:
            return rejected("buffer source memory-pool identity/domain mismatch")
        if not source_pool.is_fresh_at(now_ns) or descriptor.size_bytes > source_pool.capacity_bytes:
            return rejected("buffer source memory pool is stale or too small")
        if descriptor.secure and not source_pool.secure:
            return rejected("buffer claims secure storage but producer pool is not secure")
        if source_node.owner_domain != descriptor.owner_domain or destination_node.owner_domain != descriptor.owner_domain:
            return rejected("buffer owner domain does not match source and destination")
        if request.required_capability and request.required_capability not in destination_node.capabilities:
            return rejected("destination lacks required buffer-consumer capability")
        if _PRIVACY_RANK[destination_node.max_processing_privacy] < _PRIVACY_RANK[descriptor.privacy_class]:
            return rejected("destination processing privacy ceiling is insufficient")
        if descriptor.data_class in self.RAW_CLASSES and source_node.node_id != destination_node.node_id:
            if not request.allow_sensitive_export or request.export_consent_ref is None:
                return rejected("raw sensor data remains local without a scoped export permission")
            if descriptor.export_consent_ref != request.export_consent_ref:
                return rejected("export consent does not match the buffer's permission record")
            if descriptor.export_consent_expires_at_ns is None or now_ns >= descriptor.export_consent_expires_at_ns:
                return rejected("raw sensor export consent has expired")
        secure_required = (
            request.require_secure_memory
            or descriptor.data_class in self.RAW_CLASSES
            or descriptor.privacy_class in {PrivacyClass.SENSITIVE, PrivacyClass.BIOMETRIC}
        )
        if secure_required and not descriptor.secure:
            return rejected("sensitive buffer is not marked secure")

        profile = self.profiles.get(destination_node.node_id)
        if profile is None or not profile.is_fresh_at(now_ns):
            return rejected("destination compute/memory profile is unavailable or stale")
        pools = [
            pool for pool in profile.memory_pools
            if pool.is_fresh_at(now_ns)
            and pool.free_bytes >= descriptor.size_bytes
            and _PRIVACY_RANK[pool.privacy_ceiling] >= _PRIVACY_RANK[descriptor.privacy_class]
            and (request.required_memory_domain is None or pool.domain is request.required_memory_domain)
            and (not secure_required or pool.secure)
        ]
        if not pools:
            return rejected("destination has no fresh compatible memory pool")
        pool = sorted(pools, key=lambda x: (x.domain.value, x.pool_id))[0]

        if source_node.node_id == destination_node.node_id:
            local_zero_copy = (
                pool.pool_id == descriptor.memory_pool_id
                and pool.zero_copy_local
                and pool.domain is descriptor.memory_domain
                and (not secure_required or pool.secure)
                and (descriptor.memory_domain is not MemoryDomain.PINNED_SHARED or pool.dma_buf_import)
            )
            return BufferTransferPlan(
                request.request_id, descriptor.buffer_id, descriptor.producer_node_id,
                destination_node.node_id,
                BufferTransferMode.LOCAL_ZERO_COPY if local_zero_copy else BufferTransferMode.LOCAL_COPY,
                None, pool.pool_id, descriptor.size_bytes, descriptor.privacy_class,
                min(descriptor.valid_until_ns, now_ns + profile.valid_for_ns),
                "same-node buffer import admitted; platform adapter owns allocation/cache fences",
            )

        decision = self.fabric.route(
            source_node.node_id, destination_node.node_id,
            plane=ConnectivityPlane.DATA, payload_bytes=descriptor.size_bytes,
            now_ns=now_ns,
        )
        if decision.status is not RouteStatus.ROUTED or decision.route is None:
            return rejected("no admissible data-plane route: " + decision.reason)
        route = decision.route
        if request.max_transfer_p95_ns is not None and route.latency_p95_ns > request.max_transfer_p95_ns:
            return rejected("data-plane route exceeds transfer latency budget")
        return BufferTransferPlan(
            request.request_id, descriptor.buffer_id, descriptor.producer_node_id,
            destination_node.node_id, BufferTransferMode.NETWORK_STREAM, route,
            pool.pool_id, descriptor.size_bytes, descriptor.privacy_class,
            min(descriptor.valid_until_ns, now_ns + profile.valid_for_ns),
            "cross-node data stream admitted; raw pointers are not portable and payload uses authenticated adapter",
        )


__all__ = [
    "BufferDataClass", "BufferAccessMode", "BufferTransferMode",
    "ComputeBufferDescriptor", "BufferAccessRequest", "BufferTransferPlan",
    "ComputeBufferRegistry", "BufferTransferPlanner",
]
