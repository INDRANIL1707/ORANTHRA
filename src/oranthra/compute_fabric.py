"""ORANTHRA compute fabric: endpoint profiles, model residency, reservations and puck links.

The existing ComputePlacementBroker remains the policy scorer. This layer
adds engine/model/memory compatibility and a resource-reservation/execution
receipt lifecycle. It does not start a process or invoke a device provider.
All hardware measurements and provider receipts must come from host adapters.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import threading
from types import MappingProxyType
from typing import Callable, Mapping, Sequence

from .os_layer import PrivacyClass
from .placement import (
    ComputePlacementBroker, ComputeWorkload, PlacementDecision, PlacementStatus,
    ProviderResources,
)
from .system_fabric import (
    ComputeTier, ConnectivityPlane, NodeDescriptor, Route, RouteStatus, SystemFabric,
)


_PRIVACY_RANK = {
    PrivacyClass.PUBLIC: 0,
    PrivacyClass.PERSONAL: 1,
    PrivacyClass.SENSITIVE: 2,
    PrivacyClass.BIOMETRIC: 3,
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


class ComputeNodeRole(str, Enum):
    MAIN_COMPUTE_PUCK = "main_compute_puck"
    VISOR_EDGE = "visor_edge"
    PHONE = "phone"
    TABLET = "tablet"
    WORKSTATION = "workstation"
    ROBOT = "robot"
    ENVIRONMENT = "environment"
    REMOTE_PROVIDER = "remote_provider"


class AcceleratorKind(str, Enum):
    CPU = "cpu"
    GPU = "gpu"
    NPU = "npu"
    DSP = "dsp"
    ISP = "isp"
    FPGA = "fpga"
    OPTICAL_ENGINE = "optical_engine"


class MemoryDomain(str, Enum):
    SYSTEM_UNIFIED = "system_unified"
    HOST_DRAM = "host_dram"
    DEVICE_LOCAL = "device_local"
    PINNED_SHARED = "pinned_shared"
    SECURE = "secure"
    OPTICAL_BUFFER = "optical_buffer"


class PowerMode(str, Enum):
    BATTERY = "battery"
    USB_POWERED = "usb_powered"
    USB_PD_SINK = "usb_pd_sink"
    EXTERNAL_SUPPLY = "external_supply"


class PuckTransport(str, Enum):
    BLE = "ble"
    USB_C = "usb_c"
    WIFI_DIRECT = "wifi_direct"
    WIFI = "wifi"
    ETHERNET = "ethernet"
    PCIE_TUNNEL = "pcie_tunnel"
    PROPRIETARY_LOCAL = "proprietary_local"


class ModelResidencyState(str, Enum):
    WARM = "warm"
    COLD = "cold"
    LOADING = "loading"
    FAILED = "failed"


class ExecutionState(str, Enum):
    RESERVED = "reserved"
    ACCEPTED = "accepted"
    RUNNING = "running"
    CANCEL_REQUESTED = "cancel_requested"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"
    EXPIRED = "expired"


class ProviderReceiptKind(str, Enum):
    ACCEPTED = "accepted"
    STARTED = "started"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class AcceleratorProfile:
    engine_id: str
    kind: AcceleratorKind
    vendor: str
    architecture: str
    supported_kernel_ids: frozenset[str]
    supported_capabilities: frozenset[str]
    supported_precisions: frozenset[str]
    supported_runtimes: frozenset[str]
    max_concurrent_contexts: int
    max_tensor_bytes: int
    profile_epoch: int

    def __post_init__(self):
        for name in ("engine_id", "vendor", "architecture"):
            _text(getattr(self, name), name)
        if not isinstance(self.kind, AcceleratorKind):
            raise ValueError("kind must use AcceleratorKind")
        for name in ("supported_kernel_ids", "supported_capabilities",
                     "supported_precisions", "supported_runtimes"):
            values = frozenset(getattr(self, name))
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            object.__setattr__(self, name, values)
        _uint(self.max_concurrent_contexts, "max_concurrent_contexts", positive=True)
        _uint(self.max_tensor_bytes, "max_tensor_bytes", positive=True)
        _uint(self.profile_epoch, "profile_epoch", positive=True)


@dataclass(frozen=True)
class MemoryPoolProfile:
    pool_id: str
    domain: MemoryDomain
    capacity_bytes: int
    free_bytes: int
    privacy_ceiling: PrivacyClass
    secure: bool
    zero_copy_local: bool
    dma_buf_import: bool
    observed_at_ns: int
    valid_for_ns: int

    def __post_init__(self):
        _text(self.pool_id, "pool_id")
        if not isinstance(self.domain, MemoryDomain) or not isinstance(self.privacy_ceiling, PrivacyClass):
            raise ValueError("memory domain and privacy ceiling must use declared enums")
        for name in ("capacity_bytes", "free_bytes", "observed_at_ns"):
            _uint(getattr(self, name), name)
        _uint(self.valid_for_ns, "valid_for_ns", positive=True)
        if self.capacity_bytes < 1 or self.free_bytes > self.capacity_bytes:
            raise ValueError("memory pool capacity/free values are inconsistent")
        for name in ("secure", "zero_copy_local", "dma_buf_import"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be boolean")

    def is_fresh_at(self, now_ns: int) -> bool:
        return self.observed_at_ns <= now_ns and now_ns - self.observed_at_ns <= self.valid_for_ns


@dataclass(frozen=True)
class ComputeNodeProfile:
    node_id: str
    role: ComputeNodeRole
    profile_id: str
    configuration_epoch: int
    accelerators: tuple[AcceleratorProfile, ...]
    memory_pools: tuple[MemoryPoolProfile, ...]
    runtime_ids: frozenset[str]
    power_mode: PowerMode
    local_sensor_ingress: frozenset[str]
    local_fallback_capabilities: frozenset[str]
    secure_boot_verified: bool
    secure_execution_available: bool
    power_headroom_mw: int
    thermal_headroom_millic: int
    profiled_at_ns: int
    valid_for_ns: int
    supported_puck_transports: frozenset[PuckTransport] = frozenset()

    def __post_init__(self):
        _text(self.node_id, "node_id")
        _text(self.profile_id, "profile_id")
        if not isinstance(self.role, ComputeNodeRole) or not isinstance(self.power_mode, PowerMode):
            raise ValueError("role and power_mode must use declared enums")
        _uint(self.configuration_epoch, "configuration_epoch", positive=True)
        _uint(self.power_headroom_mw, "power_headroom_mw")
        _uint(self.thermal_headroom_millic, "thermal_headroom_millic")
        _uint(self.profiled_at_ns, "profiled_at_ns")
        _uint(self.valid_for_ns, "valid_for_ns", positive=True)
        accelerators = tuple(self.accelerators)
        pools = tuple(self.memory_pools)
        if not accelerators or any(not isinstance(x, AcceleratorProfile) for x in accelerators):
            raise ValueError("at least one valid accelerator profile is required")
        if not pools or any(not isinstance(x, MemoryPoolProfile) for x in pools):
            raise ValueError("at least one valid memory pool is required")
        if len({x.engine_id for x in accelerators}) != len(accelerators):
            raise ValueError("accelerator engine IDs must be unique per node")
        if len({x.pool_id for x in pools}) != len(pools):
            raise ValueError("memory pool IDs must be unique per node")
        runtimes = frozenset(self.runtime_ids)
        sensors = frozenset(self.local_sensor_ingress)
        fallbacks = frozenset(self.local_fallback_capabilities)
        transports = frozenset(self.supported_puck_transports)
        for values, name in ((runtimes, "runtime_ids"), (sensors, "local_sensor_ingress"),
                             (fallbacks, "local_fallback_capabilities")):
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
        if any(not isinstance(x, PuckTransport) for x in transports):
            raise ValueError("supported_puck_transports must use PuckTransport")
        for name in ("secure_boot_verified", "secure_execution_available"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be boolean")
        object.__setattr__(self, "accelerators", accelerators)
        object.__setattr__(self, "memory_pools", pools)
        object.__setattr__(self, "runtime_ids", runtimes)
        object.__setattr__(self, "local_sensor_ingress", sensors)
        object.__setattr__(self, "local_fallback_capabilities", fallbacks)
        object.__setattr__(self, "supported_puck_transports", transports)

    def is_fresh_at(self, now_ns: int) -> bool:
        return self.profiled_at_ns <= now_ns and now_ns - self.profiled_at_ns <= self.valid_for_ns

    def engines_for(self, kernel_id: str, kind: AcceleratorKind,
                    required_capabilities: frozenset[str], precision: str) -> tuple[AcceleratorProfile, ...]:
        return tuple(sorted(
            (x for x in self.accelerators
             if x.kind is kind and kernel_id in x.supported_kernel_ids
             and required_capabilities.issubset(x.supported_capabilities)
             and precision in x.supported_precisions),
            key=lambda x: x.engine_id,
        ))


@dataclass(frozen=True)
class ModelResidency:
    node_id: str
    model_id: str
    model_version: str
    checkpoint_sha256: str
    engine_ids: frozenset[str]
    memory_bytes: int
    privacy_class: PrivacyClass
    state: ModelResidencyState
    loaded_at_ns: int
    valid_until_ns: int
    runtime_id: str
    state_schema_id: str | None = None

    def __post_init__(self):
        for name in ("node_id", "model_id", "model_version", "runtime_id"):
            _text(getattr(self, name), name)
        _sha(self.checkpoint_sha256, "checkpoint_sha256")
        _uint(self.memory_bytes, "memory_bytes", positive=True)
        if not isinstance(self.privacy_class, PrivacyClass):
            raise ValueError("privacy_class must use PrivacyClass")
        _uint(self.loaded_at_ns, "loaded_at_ns")
        _uint(self.valid_until_ns, "valid_until_ns", positive=True)
        if self.valid_until_ns <= self.loaded_at_ns:
            raise ValueError("model residency expiry must follow load time")
        engines = frozenset(self.engine_ids)
        if not engines:
            raise ValueError("model residency must identify at least one engine")
        object.__setattr__(self, "engine_ids", engines)
        if not isinstance(self.state, ModelResidencyState):
            raise ValueError("state must use ModelResidencyState")
        if self.state_schema_id is not None:
            _text(self.state_schema_id, "state_schema_id")

    def is_usable_at(self, now_ns: int, engine_id: str) -> bool:
        return (
            self.state is ModelResidencyState.WARM
            and self.loaded_at_ns <= now_ns < self.valid_until_ns
            and engine_id in self.engine_ids
        )


@dataclass(frozen=True)
class ComputeStageContract:
    stage_id: str
    workload: ComputeWorkload
    required_engine: AcceleratorKind
    precision: str
    runtime_id: str
    required_model_id: str | None = None
    required_model_version: str | None = None
    required_model_sha256: str | None = None
    require_warm_model: bool = False
    require_secure_memory: bool = False
    required_memory_domain: MemoryDomain | None = None
    stateful: bool = False
    state_schema_id: str | None = None
    state_checkpoint_ref: str | None = None
    input_buffer_refs: tuple[str, ...] = ()
    output_schema_id: str = "oranthra.compute-result.v1"

    def __post_init__(self):
        _text(self.stage_id, "stage_id")
        if not isinstance(self.workload, ComputeWorkload):
            raise ValueError("workload must be ComputeWorkload")
        if not isinstance(self.required_engine, AcceleratorKind):
            raise ValueError("required_engine must use AcceleratorKind")
        _text(self.precision, "precision")
        _text(self.runtime_id, "runtime_id")
        _text(self.output_schema_id, "output_schema_id")
        for name in ("required_model_id", "required_model_version",
                     "state_schema_id", "state_checkpoint_ref"):
            value = getattr(self, name)
            if value is not None:
                _text(value, name)
        if self.required_model_sha256 is not None:
            _sha(self.required_model_sha256, "required_model_sha256")
        if self.require_warm_model and not (
            self.required_model_id and self.required_model_version and self.required_model_sha256
        ):
            raise ValueError("warm model requirement needs exact model ID, version and checkpoint hash")
        if self.required_memory_domain is not None and not isinstance(self.required_memory_domain, MemoryDomain):
            raise ValueError("required_memory_domain must use MemoryDomain")
        if not isinstance(self.require_warm_model, bool) or not isinstance(self.require_secure_memory, bool) or not isinstance(self.stateful, bool):
            raise ValueError("stage flags must be boolean")
        if self.stateful and self.state_schema_id is None:
            raise ValueError("stateful stage requires an explicit state schema")
        refs = tuple(self.input_buffer_refs)
        if len(refs) != len(set(refs)) or any(not isinstance(x, str) or not x.strip() for x in refs):
            raise ValueError("input_buffer_refs must be unique non-empty references")
        object.__setattr__(self, "input_buffer_refs", refs)


@dataclass(frozen=True)
class ComputeStageDecision:
    stage_id: str
    placement: PlacementDecision
    selected_engine_id: str | None
    selected_memory_pool_id: str | None
    model_residency: ModelResidency | None
    reason: str


@dataclass(frozen=True)
class ComputeReservation:
    reservation_id: str
    stage_id: str
    workload_id: str
    node_id: str
    engine_id: str
    memory_pool_id: str
    memory_bytes: int
    model_sha256: str | None
    configuration_epoch: int
    created_at_ns: int
    expires_at_ns: int
    state: ExecutionState
    lease_epoch: int

    def __post_init__(self):
        for name in ("reservation_id", "stage_id", "workload_id", "node_id",
                     "engine_id", "memory_pool_id"):
            _text(getattr(self, name), name)
        if self.model_sha256 is not None:
            _sha(self.model_sha256, "model_sha256")
        for name in ("memory_bytes", "configuration_epoch", "lease_epoch"):
            _uint(getattr(self, name), name, positive=True)
        for name in ("created_at_ns", "expires_at_ns"):
            _uint(getattr(self, name), name)
        if self.expires_at_ns <= self.created_at_ns:
            raise ValueError("reservation expiry must follow creation")
        if not isinstance(self.state, ExecutionState):
            raise ValueError("state must use ExecutionState")


@dataclass(frozen=True)
class ProviderExecutionReceipt:
    receipt_id: str
    reservation_id: str
    workload_id: str
    node_id: str
    execution_id: str
    engine_id: str
    provider_identity_ref: str
    verifier_ref: str
    signature_ref: str
    configuration_epoch: int
    lease_epoch: int
    model_sha256: str | None
    kind: ProviderReceiptKind
    event_time_ns: int
    output_buffer_refs: tuple[str, ...] = ()
    result_sha256: str | None = None
    failure_code: str | None = None
    idempotency_key: str = ""

    def __post_init__(self):
        for name in ("receipt_id", "reservation_id", "workload_id", "node_id",
                     "execution_id", "engine_id", "provider_identity_ref",
                     "verifier_ref", "signature_ref", "idempotency_key"):
            _text(getattr(self, name), name)
        for name in ("configuration_epoch", "lease_epoch"):
            _uint(getattr(self, name), name, positive=True)
        _uint(self.event_time_ns, "event_time_ns")
        if self.model_sha256 is not None:
            _sha(self.model_sha256, "model_sha256")
        if not isinstance(self.kind, ProviderReceiptKind):
            raise ValueError("kind must use ProviderReceiptKind")
        refs = tuple(self.output_buffer_refs)
        if len(refs) != len(set(refs)) or any(not isinstance(x, str) or not x.strip() for x in refs):
            raise ValueError("output_buffer_refs must be unique non-empty references")
        object.__setattr__(self, "output_buffer_refs", refs)
        if self.result_sha256 is not None:
            _sha(self.result_sha256, "result_sha256")
        if self.failure_code is not None:
            _text(self.failure_code, "failure_code")
        if self.kind is ProviderReceiptKind.SUCCEEDED and (not refs or self.result_sha256 is None):
            raise ValueError("successful execution requires output buffer refs and result hash")
        if self.kind is ProviderReceiptKind.FAILED and self.failure_code is None:
            raise ValueError("failed execution requires failure_code")


@dataclass(frozen=True)
class ComputeStagePlan:
    stage: ComputeStageContract
    decision: ComputeStageDecision
    planned_at_ns: int


@dataclass(frozen=True)
class PuckClockSyncEvidence:
    endpoint_a: str
    endpoint_b: str
    reference_clock_id: str
    offset_ns: int
    drift_ppb: float
    uncertainty_ns: int
    observed_at_ns: int
    valid_until_ns: int
    sample_count: int
    method_ref: str

    def __post_init__(self):
        for name in ("endpoint_a", "endpoint_b", "reference_clock_id", "method_ref"):
            _text(getattr(self, name), name)
        if self.endpoint_a == self.endpoint_b:
            raise ValueError("clock sync requires two distinct endpoints")
        if isinstance(self.offset_ns, bool) or not isinstance(self.offset_ns, int):
            raise ValueError("offset_ns must be an integer")
        if isinstance(self.drift_ppb, bool) or not isinstance(self.drift_ppb, (int, float)) or not math.isfinite(float(self.drift_ppb)):
            raise ValueError("drift_ppb must be finite")
        for name in ("uncertainty_ns", "observed_at_ns", "valid_until_ns", "sample_count"):
            _uint(getattr(self, name), name, positive=(name == "sample_count"))
        if self.valid_until_ns <= self.observed_at_ns:
            raise ValueError("clock-sync validity must follow observation")


@dataclass(frozen=True)
class PuckRoutePair:
    first_to_second: Route
    second_to_first: Route

    def __post_init__(self):
        if self.first_to_second.plane is not self.second_to_first.plane:
            raise ValueError("bidirectional routes must use the same plane")
        if self.first_to_second.source_node_id != self.second_to_first.target_node_id or self.first_to_second.target_node_id != self.second_to_first.source_node_id:
            raise ValueError("route pair endpoints are not reversed")


@dataclass(frozen=True)
class PuckLinkBudget:
    control_max_p95_ns: int
    data_max_p95_ns: int
    event_time_max_p95_ns: int
    minimum_data_bandwidth_bytes_per_s: int
    require_direct_data_link: bool = True
    maximum_event_time_uncertainty_ns: int = 2_000_000
    minimum_clock_sync_samples: int = 8
    maximum_loss_ppm: int = 1000
    healthy_samples_to_recover: int = 3

    def __post_init__(self):
        for name in ("control_max_p95_ns", "data_max_p95_ns", "event_time_max_p95_ns",
                     "minimum_data_bandwidth_bytes_per_s", "maximum_event_time_uncertainty_ns",
                     "minimum_clock_sync_samples", "healthy_samples_to_recover"):
            _uint(getattr(self, name), name, positive=True)
        _uint(self.maximum_loss_ppm, "maximum_loss_ppm")
        if self.maximum_loss_ppm > 1_000_000:
            raise ValueError("maximum_loss_ppm cannot exceed one million")
        if not isinstance(self.require_direct_data_link, bool):
            raise ValueError("require_direct_data_link must be boolean")


class PuckLinkState(str, Enum):
    BOUND = "bound"
    READY = "ready"
    DEGRADED = "degraded"
    RECOVERING = "recovering"
    REVOKED = "revoked"


@dataclass(frozen=True)
class PuckPlaneHealth:
    plane: ConnectivityPlane
    forward_latency_p95_ns: int
    reverse_latency_p95_ns: int
    bandwidth_bytes_per_s: int
    loss_ppm: int
    event_time_uncertainty_ns: int
    observed_at_ns: int
    valid_for_ns: int
    sample_count: int

    def __post_init__(self):
        if self.plane not in {ConnectivityPlane.CONTROL, ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME}:
            raise ValueError("only the required puck network planes have health metrics")
        for name in ("forward_latency_p95_ns", "reverse_latency_p95_ns",
                     "bandwidth_bytes_per_s", "valid_for_ns", "sample_count"):
            _uint(getattr(self, name), name, positive=True)
        for name in ("loss_ppm", "event_time_uncertainty_ns", "observed_at_ns"):
            _uint(getattr(self, name), name)
        if self.loss_ppm > 1_000_000:
            raise ValueError("loss_ppm cannot exceed one million")


@dataclass(frozen=True)
class PuckLinkHealthSnapshot:
    binding_id: str
    observed_at_ns: int
    valid_for_ns: int
    planes: Mapping[ConnectivityPlane, PuckPlaneHealth]
    source_measurement_ref: str

    def __post_init__(self):
        _text(self.binding_id, "binding_id")
        _text(self.source_measurement_ref, "source_measurement_ref")
        _uint(self.observed_at_ns, "observed_at_ns")
        _uint(self.valid_for_ns, "valid_for_ns", positive=True)
        copied = dict(self.planes)
        required = {ConnectivityPlane.CONTROL, ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME}
        if set(copied) != required:
            raise ValueError("puck health snapshot must contain every required plane")
        for plane, health in copied.items():
            if not isinstance(health, PuckPlaneHealth) or health.plane is not plane:
                raise ValueError("plane health map key does not match PuckPlaneHealth")
            if health.observed_at_ns != self.observed_at_ns:
                raise ValueError("per-plane measurement timestamps must share one snapshot time")
        object.__setattr__(self, "planes", MappingProxyType(copied))


@dataclass(frozen=True)
class PuckConnectionRecord:
    binding: PuckPeripheralBinding
    budget: PuckLinkBudget
    state: PuckLinkState
    healthy_consecutive_samples: int
    last_health: PuckLinkHealthSnapshot | None
    updated_at_ns: int
    reason: str


class PuckConnectionSupervisor:
    """Per-plane health state with immediate degradation and hysteretic recovery."""

    REQUIRED = (ConnectivityPlane.CONTROL, ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME)

    def __init__(self, *, health_verifier: Callable[[PuckLinkHealthSnapshot], bool]):
        if not callable(health_verifier):
            raise ValueError("trusted puck health measurement verifier is required")
        self.health_verifier = health_verifier
        self._records: dict[str, PuckConnectionRecord] = {}
        self._lock = threading.RLock()

    def register(self, binding: PuckPeripheralBinding, budget: PuckLinkBudget,
                 *, now_ns: int) -> PuckConnectionRecord:
        if not isinstance(binding, PuckPeripheralBinding) or not isinstance(budget, PuckLinkBudget):
            raise ValueError("binding and budget must use declared contracts")
        _uint(now_ns, "now_ns")
        with self._lock:
            prior = self._records.get(binding.binding_id)
            if prior is not None:
                if prior.binding != binding or prior.budget != budget:
                    raise ValueError("puck binding ID reused with different contract")
                return prior
            record = PuckConnectionRecord(
                binding, budget, PuckLinkState.BOUND, 0, None, now_ns,
                "transport and per-plane routes bound; awaiting live health samples",
            )
            self._records[binding.binding_id] = record
            return record

    def observe(self, snapshot: PuckLinkHealthSnapshot, *, now_ns: int) -> PuckConnectionRecord:
        if not isinstance(snapshot, PuckLinkHealthSnapshot):
            raise ValueError("snapshot must use PuckLinkHealthSnapshot")
        _uint(now_ns, "now_ns")
        if not self.health_verifier(snapshot):
            raise PermissionError("puck link health measurement verification failed")
        with self._lock:
            prior = self._records[snapshot.binding_id]
            if prior.state is PuckLinkState.REVOKED:
                raise PermissionError("revoked puck binding cannot accept health samples")
            if snapshot.observed_at_ns > now_ns or now_ns >= snapshot.observed_at_ns + snapshot.valid_for_ns:
                raise ValueError("puck link health snapshot is future-dated or expired")
            if prior.last_health is not None and snapshot.observed_at_ns <= prior.last_health.observed_at_ns:
                raise ValueError("puck link health measurement time must advance")
            failures = []
            limits = {
                ConnectivityPlane.CONTROL: prior.budget.control_max_p95_ns,
                ConnectivityPlane.DATA: prior.budget.data_max_p95_ns,
                ConnectivityPlane.EVENT_TIME: prior.budget.event_time_max_p95_ns,
            }
            for plane in self.REQUIRED:
                health = snapshot.planes[plane]
                if health.observed_at_ns + health.valid_for_ns <= now_ns:
                    failures.append(f"{plane.value}:stale")
                if health.forward_latency_p95_ns > limits[plane] or health.reverse_latency_p95_ns > limits[plane]:
                    failures.append(f"{plane.value}:latency")
                if health.loss_ppm > prior.budget.maximum_loss_ppm:
                    failures.append(f"{plane.value}:loss")
                if plane is ConnectivityPlane.DATA and health.bandwidth_bytes_per_s < prior.budget.minimum_data_bandwidth_bytes_per_s:
                    failures.append("data:bandwidth")
                if plane is ConnectivityPlane.EVENT_TIME and health.event_time_uncertainty_ns > prior.budget.maximum_event_time_uncertainty_ns:
                    failures.append("event_time:uncertainty")
            if failures:
                state = PuckLinkState.DEGRADED
                count = 0
                reason = "required puck interlink plane outside health budget: " + ",".join(failures)
            else:
                count = prior.healthy_consecutive_samples + 1
                if prior.state is PuckLinkState.READY:
                    state = PuckLinkState.READY
                    reason = "all required puck planes remain within measured health budgets"
                elif count >= prior.budget.healthy_samples_to_recover:
                    state = PuckLinkState.READY
                    reason = "sustained healthy samples satisfied recovery hysteresis"
                else:
                    state = PuckLinkState.RECOVERING
                    reason = "link recovering; waiting for additional consecutive healthy samples"
            record = PuckConnectionRecord(
                prior.binding, prior.budget, state, count, snapshot, now_ns, reason,
            )
            self._records[snapshot.binding_id] = record
            return record

    def revoke(self, binding_id: str, *, now_ns: int, reason: str) -> PuckConnectionRecord:
        _text(binding_id, "binding_id")
        _text(reason, "reason")
        _uint(now_ns, "now_ns")
        with self._lock:
            prior = self._records[binding_id]
            record = PuckConnectionRecord(
                prior.binding, prior.budget, PuckLinkState.REVOKED, 0,
                prior.last_health, now_ns, reason,
            )
            self._records[binding_id] = record
            return record

    def get(self, binding_id: str) -> PuckConnectionRecord:
        with self._lock:
            return self._records[binding_id]


@dataclass(frozen=True)
class PuckPeripheralBinding:
    binding_id: str
    puck_node_id: str
    peripheral_node_id: str
    peripheral_role: ComputeNodeRole
    plane_transports: Mapping[ConnectivityPlane, PuckTransport]
    routes: Mapping[ConnectivityPlane, PuckRoutePair]
    event_time_uncertainty_ns: int
    established_at_ns: int
    configuration_epoch: int
    power_mode: PowerMode
    reason: str

    def __post_init__(self):
        for name in ("binding_id", "puck_node_id", "peripheral_node_id", "reason"):
            _text(getattr(self, name), name)
        if self.puck_node_id == self.peripheral_node_id:
            raise ValueError("puck and peripheral must be different nodes")
        if not isinstance(self.peripheral_role, ComputeNodeRole) or not isinstance(self.power_mode, PowerMode):
            raise ValueError("binding role and power mode must use declared enums")
        required = {ConnectivityPlane.CONTROL, ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME}
        transports = dict(self.plane_transports)
        copied = dict(self.routes)
        if set(transports) != required or set(copied) != required:
            raise ValueError("puck binding requires one transport and bidirectional route pair per required plane")
        if any(not isinstance(k, ConnectivityPlane) or not isinstance(v, PuckTransport) for k, v in transports.items()):
            raise ValueError("plane_transports must map ConnectivityPlane to PuckTransport")
        if any(not isinstance(v, PuckRoutePair) for v in copied.values()):
            raise ValueError("routes must map planes to PuckRoutePair")
        object.__setattr__(self, "plane_transports", MappingProxyType(transports))
        object.__setattr__(self, "routes", MappingProxyType(copied))
        _uint(self.event_time_uncertainty_ns, "event_time_uncertainty_ns")
        _uint(self.established_at_ns, "established_at_ns")
        _uint(self.configuration_epoch, "configuration_epoch", positive=True)


class PuckBindingManager:
    """Bind a main compute puck to a visor/phone using independently measured planes."""

    ALLOWED_PERIPHERALS = {
        ComputeNodeRole.VISOR_EDGE, ComputeNodeRole.PHONE, ComputeNodeRole.TABLET,
    }

    def __init__(
        self,
        fabric: SystemFabric,
        profiles: Mapping[str, ComputeNodeProfile],
        *,
        clock_sync_verifier: Callable[[PuckClockSyncEvidence], bool],
    ) -> None:
        if not isinstance(fabric, SystemFabric):
            raise ValueError("fabric must be SystemFabric")
        if not callable(clock_sync_verifier):
            raise ValueError("trusted puck clock-sync measurement verifier is required")
        self.fabric = fabric
        self.profiles = dict(profiles)
        self.clock_sync_verifier = clock_sync_verifier

    def bind(
        self,
        binding_id: str,
        puck_node_id: str,
        peripheral_node_id: str,
        *,
        plane_transports: Mapping[ConnectivityPlane, PuckTransport],
        budget: PuckLinkBudget,
        power_mode: PowerMode,
        clock_sync: PuckClockSyncEvidence,
        now_ns: int,
    ) -> PuckPeripheralBinding:
        for value, name in ((binding_id, "binding_id"), (puck_node_id, "puck_node_id"),
                            (peripheral_node_id, "peripheral_node_id")):
            _text(value, name)
        _uint(now_ns, "now_ns")
        puck = self.profiles.get(puck_node_id)
        peripheral = self.profiles.get(peripheral_node_id)
        if puck is None or puck.role is not ComputeNodeRole.MAIN_COMPUTE_PUCK:
            raise PermissionError("source endpoint is not a registered MAIN_COMPUTE_PUCK")
        if peripheral is None or peripheral.role not in self.ALLOWED_PERIPHERALS:
            raise PermissionError("peripheral must be a registered visor, phone or tablet")
        if not puck.is_fresh_at(now_ns) or not peripheral.is_fresh_at(now_ns):
            raise RuntimeError("puck or peripheral compute profile is stale")
        required_planes = {ConnectivityPlane.CONTROL, ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME}
        transports = dict(plane_transports)
        if set(transports) != required_planes or any(not isinstance(x, PuckTransport) for x in transports.values()):
            raise ValueError("plane_transports must declare control, data and event-time transports")
        for plane, transport in transports.items():
            if transport not in puck.supported_puck_transports or transport not in peripheral.supported_puck_transports:
                raise PermissionError(f"{plane.value} transport is not declared by both endpoint profiles")
        if clock_sync.sample_count < budget.minimum_clock_sync_samples:
            raise RuntimeError("clock-sync sample count is below the required measurement minimum")
        if not isinstance(clock_sync, PuckClockSyncEvidence):
            raise ValueError("measured PuckClockSyncEvidence is required")
        if not self.clock_sync_verifier(clock_sync):
            raise PermissionError("puck clock-sync measurement verification failed")
        if {clock_sync.endpoint_a, clock_sync.endpoint_b} != {puck_node_id, peripheral_node_id}:
            raise PermissionError("clock-sync evidence belongs to a different endpoint pair")
        if not clock_sync.observed_at_ns <= now_ns < clock_sync.valid_until_ns:
            raise RuntimeError("clock-sync evidence is stale or future-dated")
        drift_growth = math.ceil(abs(float(clock_sync.drift_ppb)) * (now_ns - clock_sync.observed_at_ns) / 1_000_000_000)
        event_uncertainty = clock_sync.uncertainty_ns + drift_growth
        if event_uncertainty > budget.maximum_event_time_uncertainty_ns:
            raise RuntimeError("measured event-time uncertainty exceeds puck-link budget")
        routes = {}
        limits = {
            ConnectivityPlane.CONTROL: budget.control_max_p95_ns,
            ConnectivityPlane.DATA: budget.data_max_p95_ns,
            ConnectivityPlane.EVENT_TIME: budget.event_time_max_p95_ns,
        }
        for plane, latency_limit in limits.items():
            payload = 512 if plane is not ConnectivityPlane.DATA else 64 * 1024
            forward = self.fabric.route(puck_node_id, peripheral_node_id, plane=plane,
                                        payload_bytes=payload, now_ns=now_ns)
            reverse = self.fabric.route(peripheral_node_id, puck_node_id, plane=plane,
                                        payload_bytes=payload, now_ns=now_ns)
            if forward.status is not RouteStatus.ROUTED or forward.route is None:
                raise RuntimeError(f"puck-to-peripheral {plane.value} route unavailable: {forward.reason}")
            if reverse.status is not RouteStatus.ROUTED or reverse.route is None:
                raise RuntimeError(f"peripheral-to-puck {plane.value} route unavailable: {reverse.reason}")
            if forward.route.latency_p95_ns > latency_limit or reverse.route.latency_p95_ns > latency_limit:
                raise RuntimeError(f"{plane.value} route exceeds puck-link p95 latency budget")
            expected_transport = transports[plane].value
            for route in (forward.route, reverse.route):
                links = [self.fabric.get_link(link_id) for link_id in route.link_path]
                if any(link is None for link in links):
                    raise RuntimeError("route link disappeared during binding")
                if any(link.transport_id != expected_transport for link in links):
                    raise RuntimeError(f"{plane.value} route contains a physical link that does not match its declared transport")
                if plane is ConnectivityPlane.DATA:
                    if budget.require_direct_data_link and (len(route.link_path) != 1 or len(route.node_path) != 2):
                        raise RuntimeError("high-rate puck data route must be direct in both directions")
                    bottleneck = min(link.bandwidth_bytes_per_s for link in links)
                    if bottleneck < budget.minimum_data_bandwidth_bytes_per_s:
                        raise RuntimeError("puck data link bandwidth is below minimum in one direction")
            routes[plane] = PuckRoutePair(forward.route, reverse.route)
        return PuckPeripheralBinding(
            binding_id, puck_node_id, peripheral_node_id, peripheral.role,
            transports, routes, event_uncertainty, now_ns,
            puck.configuration_epoch, power_mode,
            "puck/endpoint identity profiles and control/data/event-time paths admitted",
        )


class ComputeFabricCoordinator:
    """Model-aware placement and fenced resource-reservation reference coordinator."""

    def __init__(
        self,
        *,
        fabric: SystemFabric,
        profile_verifier: Callable[[ComputeNodeProfile, ProviderResources], bool],
        residency_verifier: Callable[[ModelResidency], bool],
        receipt_verifier: Callable[[ProviderExecutionReceipt], bool],
        clock_sync_verifier: Callable[[PuckClockSyncEvidence], bool],
        health_verifier: Callable[[PuckLinkHealthSnapshot], bool],
        broker: ComputePlacementBroker | None = None,
    ) -> None:
        if not isinstance(fabric, SystemFabric):
            raise ValueError("fabric must be SystemFabric")
        if (not callable(profile_verifier) or not callable(residency_verifier)
                or not callable(receipt_verifier) or not callable(clock_sync_verifier)
                or not callable(health_verifier)):
            raise ValueError("compute profile, model residency, provider receipt, clock-sync and link-health verifiers are mandatory")
        self.fabric = fabric
        self.profile_verifier = profile_verifier
        self.residency_verifier = residency_verifier
        self.receipt_verifier = receipt_verifier
        self.clock_sync_verifier = clock_sync_verifier
        self.health_verifier = health_verifier
        self.broker = broker or ComputePlacementBroker()
        self._profiles: dict[str, ComputeNodeProfile] = {}
        self._resources: dict[str, ProviderResources] = {}
        self._residencies: dict[tuple[str, str, str], ModelResidency] = {}
        self._plans: dict[str, ComputeStagePlan] = {}
        self._reservations: dict[str, ComputeReservation] = {}
        self._receipt_ids: dict[str, str] = {}
        self._execution_ids: dict[str, str] = {}
        self._last_receipt_time: dict[str, int] = {}
        self._execution_states: dict[str, ExecutionState] = {}
        self._engine_load: dict[tuple[str, str], int] = {}
        self._memory_reserved: dict[tuple[str, str], int] = {}
        self._node_reservation_epoch: dict[str, int] = {}
        self._puck_bindings: dict[str, PuckPeripheralBinding] = {}
        self.puck_supervisor = PuckConnectionSupervisor(health_verifier=health_verifier)
        self._puck_budgets: dict[str, PuckLinkBudget] = {}
        self._lock = threading.RLock()

    def endpoint_profiles(self) -> Mapping[str, ComputeNodeProfile]:
        with self._lock:
            return MappingProxyType(dict(self._profiles))

    def bind_puck_peripheral(
        self,
        binding_id: str,
        puck_node_id: str,
        peripheral_node_id: str,
        *,
        plane_transports: Mapping[ConnectivityPlane, PuckTransport],
        budget: PuckLinkBudget,
        power_mode: PowerMode,
        clock_sync: PuckClockSyncEvidence,
        now_ns: int,
    ) -> PuckPeripheralBinding:
        manager = PuckBindingManager(
            self.fabric, self.endpoint_profiles(),
            clock_sync_verifier=self.clock_sync_verifier,
        )
        binding = manager.bind(
            binding_id, puck_node_id, peripheral_node_id,
            plane_transports=plane_transports, budget=budget, power_mode=power_mode,
            clock_sync=clock_sync, now_ns=now_ns,
        )
        with self._lock:
            prior = self._puck_bindings.get(binding_id)
            if prior is not None and prior != binding:
                raise ValueError("binding_id already refers to a different puck attachment")
            self._puck_bindings[binding_id] = binding
            self._puck_budgets[binding_id] = budget
            self.puck_supervisor.register(binding, budget, now_ns=now_ns)
        return binding

    def puck_binding(self, binding_id: str) -> PuckPeripheralBinding:
        with self._lock:
            return self._puck_bindings[binding_id]

    def observe_puck_health(self, snapshot: PuckLinkHealthSnapshot, *, now_ns: int) -> PuckConnectionRecord:
        return self.puck_supervisor.observe(snapshot, now_ns=now_ns)

    def puck_connection(self, binding_id: str) -> PuckConnectionRecord:
        return self.puck_supervisor.get(binding_id)

    def revoke_puck_binding(self, binding_id: str, *, now_ns: int, reason: str) -> PuckConnectionRecord:
        return self.puck_supervisor.revoke(binding_id, now_ns=now_ns, reason=reason)

    def register_endpoint(self, profile: ComputeNodeProfile,
                          resources: ProviderResources) -> None:
        if not isinstance(profile, ComputeNodeProfile) or not isinstance(resources, ProviderResources):
            raise ValueError("profile and resource snapshot must use declared contracts")
        if profile.node_id != resources.node_id:
            raise ValueError("profile and resource snapshot node IDs differ")
        if not self.profile_verifier(profile, resources):
            raise PermissionError("compute profile/resource attestation verification failed")
        with self._lock:
            if profile.node_id in self._profiles:
                raise ValueError("compute endpoint already registered")
            if self.fabric.get_node(profile.node_id) is None:
                raise ValueError("compute endpoint must already be registered in SystemFabric")
            self._profiles[profile.node_id] = profile
            self._resources[profile.node_id] = resources

    def update_endpoint(self, profile: ComputeNodeProfile,
                        resources: ProviderResources) -> None:
        if not isinstance(profile, ComputeNodeProfile) or not isinstance(resources, ProviderResources):
            raise ValueError("profile and resources must use declared contracts")
        if profile.node_id != resources.node_id or profile.node_id not in self._profiles:
            raise ValueError("update requires a registered matching endpoint")
        if not self.profile_verifier(profile, resources):
            raise PermissionError("updated compute profile/resource attestation verification failed")
        with self._lock:
            prior = self._profiles[profile.node_id]
            if profile.configuration_epoch < prior.configuration_epoch:
                raise ValueError("compute configuration epoch cannot move backwards")
            def hardware_signature(item: ComputeNodeProfile):
                return (
                    item.node_id, item.role, item.profile_id,
                    tuple((x.engine_id, x.kind, x.vendor, x.architecture,
                           x.supported_kernel_ids, x.supported_capabilities,
                           x.supported_precisions, x.supported_runtimes,
                           x.max_concurrent_contexts, x.max_tensor_bytes, x.profile_epoch)
                          for x in item.accelerators),
                    tuple((x.pool_id, x.domain, x.capacity_bytes, x.privacy_ceiling,
                           x.secure, x.zero_copy_local, x.dma_buf_import)
                          for x in item.memory_pools),
                    item.runtime_ids, item.local_sensor_ingress,
                    item.local_fallback_capabilities, item.secure_boot_verified,
                    item.secure_execution_available, item.supported_puck_transports,
                )
            if (profile.configuration_epoch == prior.configuration_epoch
                    and hardware_signature(profile) != hardware_signature(prior)):
                raise ValueError("hardware capability changes require a new configuration epoch")
            if profile.configuration_epoch > prior.configuration_epoch:
                active = [
                    reservation for reservation in self._reservations.values()
                    if reservation.node_id == profile.node_id
                    and self._execution_states.get(reservation.reservation_id) not in {
                        ExecutionState.SUCCEEDED, ExecutionState.FAILED,
                        ExecutionState.CANCELLED, ExecutionState.EXPIRED,
                    }
                ]
                if active:
                    raise RuntimeError("hardware configuration epoch cannot change while provider executions remain unresolved")
            self._profiles[profile.node_id] = profile
            self._resources[profile.node_id] = resources

    def register_model_residency(self, residency: ModelResidency) -> None:
        if not isinstance(residency, ModelResidency):
            raise ValueError("residency must use ModelResidency")
        if not self.residency_verifier(residency):
            raise PermissionError("model residency/checkpoint attestation verification failed")
        with self._lock:
            profile = self._profiles.get(residency.node_id)
            if profile is None:
                raise ValueError("model residency endpoint is not registered")
            engine_ids = {x.engine_id for x in profile.accelerators}
            if not residency.engine_ids.issubset(engine_ids):
                raise ValueError("model residency refers to an unknown accelerator")
            if not any(pool.capacity_bytes >= residency.memory_bytes
                       and _PRIVACY_RANK[pool.privacy_ceiling] >= _PRIVACY_RANK[residency.privacy_class]
                       for pool in profile.memory_pools):
                raise ValueError("no declared memory pool can contain this model residency")
            key = (residency.node_id, residency.model_id, residency.model_version)
            prior = self._residencies.get(key)
            if prior is not None and prior != residency:
                raise ValueError("model/version residency already exists with different checkpoint or engine state")
            self._residencies[key] = residency

    def _compatible_engine(self, profile: ComputeNodeProfile, stage: ComputeStageContract,
                           now_ns: int) -> tuple[AcceleratorProfile | None, MemoryPoolProfile | None, ModelResidency | None, str]:
        if not profile.is_fresh_at(now_ns):
            return None, None, None, "compute endpoint profile is stale"
        engines = profile.engines_for(
            stage.workload.kernel_id, stage.required_engine,
            stage.workload.required_capabilities, stage.precision,
        )
        if not engines:
            return None, None, None, "required accelerator/kernel/capability/precision combination is unavailable"
        residency = None
        if stage.require_warm_model:
            key = (profile.node_id, stage.required_model_id, stage.required_model_version)
            residency = self._residencies.get(key)
            if residency is None or residency.checkpoint_sha256 != stage.required_model_sha256:
                return None, None, None, "exact required model checkpoint is not resident"
        for engine in engines:
            if stage.runtime_id not in engine.supported_runtimes:
                continue
            if residency is not None and not residency.is_usable_at(now_ns, engine.engine_id):
                continue
            resources = self._resources.get(profile.node_id)
            if resources is None or not resources.is_fresh_at(now_ns):
                return None, None, None, "compute resource snapshot is unavailable or stale"
            kernel_profile = resources.kernel_profiles.get(stage.workload.kernel_id)
            if kernel_profile is None or not kernel_profile.is_fresh_at(now_ns):
                return None, None, None, "kernel runtime/memory profile is unavailable or stale"
            execution_memory_bytes = max(
                stage.workload.memory_required_bytes,
                kernel_profile.memory_required_bytes,
            )
            for pool in profile.memory_pools:
                if not pool.is_fresh_at(now_ns):
                    continue
                if stage.required_memory_domain is not None and pool.domain is not stage.required_memory_domain:
                    continue
                reserved_bytes = self._memory_reserved.get((profile.node_id, pool.pool_id), 0)
                # Resident model bytes are already allocated by the model loader and
                # reflected in current free_bytes. Reserve only this stage's workspace.
                if reserved_bytes + execution_memory_bytes > pool.free_bytes:
                    continue
                engine_load = self._engine_load.get((profile.node_id, engine.engine_id), 0)
                if engine_load >= engine.max_concurrent_contexts:
                    continue
                required_privacy = max(
                    _PRIVACY_RANK[stage.workload.privacy_class],
                    _PRIVACY_RANK[residency.privacy_class] if residency is not None else 0,
                )
                if _PRIVACY_RANK[pool.privacy_ceiling] < required_privacy:
                    continue
                if stage.require_secure_memory and not pool.secure:
                    continue
                if stage.workload.privacy_class in {PrivacyClass.SENSITIVE, PrivacyClass.BIOMETRIC}:
                    if not profile.secure_boot_verified or not profile.secure_execution_available:
                        continue
                return engine, pool, residency, "compatible engine, model residency and memory domain"
        return None, None, None, "no fresh memory pool satisfies capacity, privacy and security requirements"

    def plan_stage(self, stage: ComputeStageContract, *, now_ns: int) -> ComputeStagePlan:
        if not isinstance(stage, ComputeStageContract):
            raise ValueError("stage must be ComputeStageContract")
        _uint(now_ns, "now_ns")
        compatible: dict[str, tuple[AcceleratorProfile, MemoryPoolProfile, ModelResidency | None]] = {}
        reasons = {}
        with self._lock:
            for node_id, profile in self._profiles.items():
                engine, pool, residency, reason = self._compatible_engine(profile, stage, now_ns)
                if engine is not None and pool is not None:
                    compatible[node_id] = (engine, pool, residency)
                else:
                    reasons[node_id] = reason
            provider_snapshots = [
                resource for node_id, resource in self._resources.items()
                if node_id in compatible
            ]
        placement = self.broker.plan(
            stage.workload, provider_snapshots, fabric=self.fabric, now_ns=now_ns,
        )
        selected_engine = selected_pool = None
        selected_residency = None
        reason = placement.reason
        if placement.selected_node_id is not None:
            selected_engine, selected_pool, selected_residency = compatible[placement.selected_node_id]
            reason = "placement proposal satisfies compute-engine, exact-model, memory/privacy and route constraints; no resources reserved"
        elif reasons:
            reason += "; compute compatibility exclusions: " + "; ".join(
                f"{node}:{why}" for node, why in sorted(reasons.items())
            )
        decision = ComputeStageDecision(
            stage.stage_id, placement,
            selected_engine.engine_id if selected_engine else None,
            selected_pool.pool_id if selected_pool else None,
            selected_residency, reason,
        )
        plan = ComputeStagePlan(stage, decision, now_ns)
        with self._lock:
            prior = self._plans.get(stage.stage_id)
            if prior is not None and any(
                reservation.stage_id == stage.stage_id
                and self._execution_states.get(reservation.reservation_id) not in {
                    ExecutionState.SUCCEEDED, ExecutionState.FAILED,
                    ExecutionState.CANCELLED, ExecutionState.EXPIRED,
                }
                for reservation in self._reservations.values()
            ):
                raise RuntimeError("cannot replace a compute plan with an active reservation")
            self._plans[stage.stage_id] = plan
        return plan

    def reserve(self, stage_id: str, *, reservation_id: str,
                now_ns: int, lease_duration_ns: int) -> ComputeReservation:
        _text(stage_id, "stage_id")
        _text(reservation_id, "reservation_id")
        _uint(now_ns, "now_ns")
        _uint(lease_duration_ns, "lease_duration_ns", positive=True)
        with self._lock:
            if reservation_id in self._reservations:
                existing = self._reservations[reservation_id]
                if existing.stage_id != stage_id:
                    raise ValueError("reservation_id reused for a different compute stage")
                if now_ns >= existing.expires_at_ns and self._execution_states.get(reservation_id) not in {
                    ExecutionState.SUCCEEDED, ExecutionState.FAILED,
                    ExecutionState.CANCELLED, ExecutionState.EXPIRED,
                }:
                    raise RuntimeError("existing reservation lease has expired and requires reconciliation")
                return existing
            plan = self._plans[stage_id]
            stage = plan.stage
            decision = plan.decision
            node_id = decision.placement.selected_node_id
            if decision.placement.status not in {
                PlacementStatus.PROPOSED_MEASURED, PlacementStatus.PROPOSED_PROFILED,
                PlacementStatus.PROVISIONAL,
            } or node_id is None:
                raise RuntimeError("cannot reserve a stage without a feasible placement proposal")
            if now_ns < plan.planned_at_ns or now_ns >= stage.workload.deadline_ns:
                raise RuntimeError("compute plan is stale or workload deadline has elapsed")
            node = self.fabric.get_node(node_id)
            profile = self._profiles[node_id]
            resources = self._resources[node_id]
            if node is None or not node.is_live_at(now_ns) or not profile.is_fresh_at(now_ns) or not resources.is_fresh_at(now_ns):
                raise RuntimeError("endpoint identity, compute profile or resource telemetry is stale")
            engine, pool, residency, reason = self._compatible_engine(profile, stage, now_ns)
            if engine is None or pool is None or engine.engine_id != decision.selected_engine_id or pool.pool_id != decision.selected_memory_pool_id:
                raise RuntimeError("compute compatibility changed after placement; re-plan required")
            engine_key = (node_id, engine.engine_id)
            pool_key = (node_id, pool.pool_id)
            engine_load = self._engine_load.get(engine_key, 0)
            memory_load = self._memory_reserved.get(pool_key, 0)
            if engine_load >= engine.max_concurrent_contexts:
                raise RuntimeError("accelerator context capacity was consumed before reservation")
            kernel_profile = resources.kernel_profiles[stage.workload.kernel_id]
            required_bytes = max(stage.workload.memory_required_bytes, kernel_profile.memory_required_bytes)
            if memory_load + required_bytes > pool.free_bytes:
                raise RuntimeError("memory reservation capacity was consumed before reservation")
            lease_epoch = self._node_reservation_epoch.get(node_id, 0) + 1
            self._node_reservation_epoch[node_id] = lease_epoch
            reservation = ComputeReservation(
                reservation_id, stage_id, stage.workload.workload_id,
                node_id, engine.engine_id, pool.pool_id, required_bytes,
                residency.checkpoint_sha256 if residency else None,
                profile.configuration_epoch, now_ns, now_ns + lease_duration_ns,
                ExecutionState.RESERVED, lease_epoch,
            )
            self._reservations[reservation_id] = reservation
            self._execution_states[reservation_id] = ExecutionState.RESERVED
            self._engine_load[engine_key] = engine_load + 1
            self._memory_reserved[pool_key] = memory_load + required_bytes
            return reservation

    def accept_provider_receipt(self, receipt: ProviderExecutionReceipt, *, now_ns: int) -> ExecutionState:
        if not isinstance(receipt, ProviderExecutionReceipt):
            raise ValueError("receipt must use ProviderExecutionReceipt")
        _uint(now_ns, "now_ns")
        with self._lock:
            fingerprint = hashlib.sha256(repr(receipt).encode("utf-8")).hexdigest()
            previous = self._receipt_ids.get(receipt.receipt_id)
            if previous is not None:
                if previous != fingerprint:
                    raise ValueError("receipt_id reused with conflicting receipt content")
                return self._execution_states[receipt.reservation_id]
            if not self.receipt_verifier(receipt):
                raise PermissionError("provider execution receipt signature/identity verification failed")
            reservation = self._reservations[receipt.reservation_id]
            if receipt.workload_id != reservation.workload_id or receipt.node_id != reservation.node_id:
                raise ValueError("provider receipt does not match reserved workload and node")
            if receipt.engine_id != reservation.engine_id:
                raise ValueError("provider receipt engine differs from reserved engine")
            if receipt.configuration_epoch != reservation.configuration_epoch or receipt.lease_epoch != reservation.lease_epoch:
                raise PermissionError("provider receipt has a stale compute configuration/lease epoch")
            if receipt.model_sha256 != reservation.model_sha256:
                raise ValueError("provider receipt model checkpoint hash mismatch")
            if receipt.event_time_ns > now_ns:
                raise ValueError("provider receipt event time cannot be in the future")
            if receipt.event_time_ns < reservation.created_at_ns or receipt.event_time_ns > reservation.expires_at_ns:
                raise ValueError("provider receipt event time is outside reservation lease")
            last_time = self._last_receipt_time.get(reservation.reservation_id)
            if last_time is not None and receipt.event_time_ns < last_time:
                raise ValueError("provider receipt event time moved backwards")
            prior_execution_id = self._execution_ids.get(reservation.reservation_id)
            if prior_execution_id is not None and prior_execution_id != receipt.execution_id:
                raise ValueError("provider changed execution_id within a reservation")
            if now_ns >= reservation.expires_at_ns and receipt.kind in {
                ProviderReceiptKind.ACCEPTED, ProviderReceiptKind.STARTED, ProviderReceiptKind.CANCELLED,
            }:
                raise RuntimeError("execution reservation lease has expired")
            previous_state = self._execution_states[reservation.reservation_id]
            allowed = {
                ExecutionState.RESERVED: {ProviderReceiptKind.ACCEPTED, ProviderReceiptKind.FAILED, ProviderReceiptKind.UNKNOWN},
                ExecutionState.ACCEPTED: {ProviderReceiptKind.STARTED, ProviderReceiptKind.FAILED, ProviderReceiptKind.CANCELLED, ProviderReceiptKind.UNKNOWN},
                ExecutionState.RUNNING: {ProviderReceiptKind.SUCCEEDED, ProviderReceiptKind.FAILED, ProviderReceiptKind.CANCELLED, ProviderReceiptKind.UNKNOWN},
                ExecutionState.CANCEL_REQUESTED: {ProviderReceiptKind.CANCELLED, ProviderReceiptKind.SUCCEEDED, ProviderReceiptKind.FAILED, ProviderReceiptKind.UNKNOWN},
                ExecutionState.UNKNOWN: {ProviderReceiptKind.ACCEPTED, ProviderReceiptKind.STARTED, ProviderReceiptKind.SUCCEEDED, ProviderReceiptKind.FAILED, ProviderReceiptKind.CANCELLED},
                ExecutionState.SUCCEEDED: set(), ExecutionState.FAILED: set(),
                ExecutionState.CANCELLED: set(), ExecutionState.EXPIRED: set(),
            }
            if receipt.kind not in allowed[previous_state]:
                raise RuntimeError(f"invalid provider execution transition from {previous_state.value} via {receipt.kind.value}")
            state_map = {
                ProviderReceiptKind.ACCEPTED: ExecutionState.ACCEPTED,
                ProviderReceiptKind.STARTED: ExecutionState.RUNNING,
                ProviderReceiptKind.SUCCEEDED: ExecutionState.SUCCEEDED,
                ProviderReceiptKind.FAILED: ExecutionState.FAILED,
                ProviderReceiptKind.CANCELLED: ExecutionState.CANCELLED,
                ProviderReceiptKind.UNKNOWN: ExecutionState.UNKNOWN,
            }
            next_state = state_map[receipt.kind]
            self._receipt_ids[receipt.receipt_id] = fingerprint
            self._execution_ids[reservation.reservation_id] = receipt.execution_id
            self._last_receipt_time[reservation.reservation_id] = receipt.event_time_ns
            self._execution_states[reservation.reservation_id] = next_state
            self._reservations[reservation.reservation_id] = ComputeReservation(
                reservation.reservation_id, reservation.stage_id, reservation.workload_id,
                reservation.node_id, reservation.engine_id, reservation.memory_pool_id,
                reservation.memory_bytes, reservation.model_sha256,
                reservation.configuration_epoch, reservation.created_at_ns,
                reservation.expires_at_ns, next_state, reservation.lease_epoch,
            )
            if next_state in {ExecutionState.SUCCEEDED, ExecutionState.FAILED, ExecutionState.CANCELLED}:
                self._release_capacity(reservation)
            # UNKNOWN retains the reservation: execution may still be active.
            return next_state

    def request_cancel(self, reservation_id: str) -> ComputeReservation:
        with self._lock:
            reservation = self._reservations[reservation_id]
            state = self._execution_states[reservation_id]
            if state in {ExecutionState.SUCCEEDED, ExecutionState.FAILED, ExecutionState.CANCELLED}:
                return reservation
            if state not in {ExecutionState.RESERVED, ExecutionState.ACCEPTED, ExecutionState.RUNNING, ExecutionState.UNKNOWN, ExecutionState.CANCEL_REQUESTED}:
                raise RuntimeError("reservation cannot be cancelled in its current state")
            updated = ComputeReservation(
                reservation.reservation_id, reservation.stage_id, reservation.workload_id,
                reservation.node_id, reservation.engine_id, reservation.memory_pool_id,
                reservation.memory_bytes, reservation.model_sha256,
                reservation.configuration_epoch, reservation.created_at_ns,
                reservation.expires_at_ns, ExecutionState.CANCEL_REQUESTED,
                reservation.lease_epoch,
            )
            self._reservations[reservation_id] = updated
            self._execution_states[reservation_id] = ExecutionState.CANCEL_REQUESTED
            return updated

    def _release_capacity(self, reservation: ComputeReservation) -> None:
        engine_key = (reservation.node_id, reservation.engine_id)
        pool_key = (reservation.node_id, reservation.memory_pool_id)
        self._engine_load[engine_key] = max(0, self._engine_load.get(engine_key, 0) - 1)
        self._memory_reserved[pool_key] = max(0, self._memory_reserved.get(pool_key, 0) - reservation.memory_bytes)

    def reservation(self, reservation_id: str) -> ComputeReservation:
        with self._lock:
            return self._reservations[reservation_id]


__all__ = [
    "ComputeNodeRole", "AcceleratorKind", "MemoryDomain", "PowerMode",
    "PuckTransport", "ModelResidencyState", "ExecutionState", "ProviderReceiptKind",
    "AcceleratorProfile", "MemoryPoolProfile", "ComputeNodeProfile", "ModelResidency",
    "ComputeStageContract", "ComputeStageDecision", "ComputeReservation",
    "ProviderExecutionReceipt", "ComputeStagePlan", "PuckLinkBudget",
    "PuckClockSyncEvidence", "PuckRoutePair", "PuckLinkState", "PuckPlaneHealth",
    "PuckLinkHealthSnapshot", "PuckConnectionRecord", "PuckConnectionSupervisor",
    "PuckPeripheralBinding", "PuckBindingManager", "ComputeFabricCoordinator",
]
