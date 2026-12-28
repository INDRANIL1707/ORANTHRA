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
from typing import Mapping, Sequence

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
                     "execution_id", "engine_id", "idempotency_key"):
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
class PuckLinkBudget:
    control_max_p95_ns: int
    data_max_p95_ns: int
    event_time_max_p95_ns: int
    minimum_data_bandwidth_bytes_per_s: int
    require_direct_data_link: bool = True
    maximum_event_time_uncertainty_ns: int = 2_000_000

    def __post_init__(self):
        for name in ("control_max_p95_ns", "data_max_p95_ns", "event_time_max_p95_ns",
                     "minimum_data_bandwidth_bytes_per_s", "maximum_event_time_uncertainty_ns"):
            _uint(getattr(self, name), name, positive=True)
        if not isinstance(self.require_direct_data_link, bool):
            raise ValueError("require_direct_data_link must be boolean")


@dataclass(frozen=True)
class PuckPeripheralBinding:
    binding_id: str
    puck_node_id: str
    peripheral_node_id: str
    peripheral_role: ComputeNodeRole
    physical_transport: PuckTransport
    routes: Mapping[ConnectivityPlane, Route]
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
        if not isinstance(self.peripheral_role, ComputeNodeRole) or not isinstance(self.physical_transport, PuckTransport) or not isinstance(self.power_mode, PowerMode):
            raise ValueError("binding role/transport/power mode must use declared enums")
        copied = dict(self.routes)
        required = {ConnectivityPlane.CONTROL, ConnectivityPlane.DATA, ConnectivityPlane.EVENT_TIME}
        if not required.issubset(copied):
            raise ValueError("puck binding requires control, data and event-time routes")
        object.__setattr__(self, "routes", MappingProxyType(copied))
        _uint(self.event_time_uncertainty_ns, "event_time_uncertainty_ns")
        _uint(self.established_at_ns, "established_at_ns")
        _uint(self.configuration_epoch, "configuration_epoch", positive=True)


class PuckBindingManager:
    """Bind a main compute puck to a visor/phone using independently measured planes."""

    ALLOWED_PERIPHERALS = {
        ComputeNodeRole.VISOR_EDGE, ComputeNodeRole.PHONE, ComputeNodeRole.TABLET,
    }

    def __init__(self, fabric: SystemFabric,
                 profiles: Mapping[str, ComputeNodeProfile]) -> None:
        if not isinstance(fabric, SystemFabric):
            raise ValueError("fabric must be SystemFabric")
        self.fabric = fabric
        self.profiles = dict(profiles)

    def bind(
        self,
        binding_id: str,
        puck_node_id: str,
        peripheral_node_id: str,
        *,
        transport: PuckTransport,
        budget: PuckLinkBudget,
        power_mode: PowerMode,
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
        if transport not in puck.supported_puck_transports or transport not in peripheral.supported_puck_transports:
            raise PermissionError("physical transport is not declared by both endpoint profiles")
        routes = {}
        limits = {
            ConnectivityPlane.CONTROL: budget.control_max_p95_ns,
            ConnectivityPlane.DATA: budget.data_max_p95_ns,
            ConnectivityPlane.EVENT_TIME: budget.event_time_max_p95_ns,
        }
        for plane, latency_limit in limits.items():
            payload = 512 if plane is not ConnectivityPlane.DATA else 64 * 1024
            decision = self.fabric.route(
                puck_node_id, peripheral_node_id, plane=plane,
                payload_bytes=payload, now_ns=now_ns,
            )
            if decision.status is not RouteStatus.ROUTED or decision.route is None:
                raise RuntimeError(f"required puck plane unavailable: {plane.value}: {decision.reason}")
            route = decision.route
            if route.latency_p95_ns > latency_limit:
                raise RuntimeError(f"{plane.value} route exceeds puck-link p95 latency budget")
            if plane is ConnectivityPlane.DATA:
                if budget.require_direct_data_link and (
                    len(route.link_path) != 1 or route.node_path != (puck_node_id, peripheral_node_id)
                ):
                    raise RuntimeError("high-rate puck data path must be a direct measured link")
                links = [self.fabric.get_link(link_id) for link_id in route.link_path]
                if any(link is None for link in links):
                    raise RuntimeError("route link disappeared during binding")
                bottleneck = min(link.bandwidth_bytes_per_s for link in links)
                if bottleneck < budget.minimum_data_bandwidth_bytes_per_s:
                    raise RuntimeError("puck data link bandwidth is below the declared minimum")
            routes[plane] = route
        # Clock uncertainty is measured by the clock-sync adapter; no arrival-time guess is used here.
        event_uncertainty = budget.maximum_event_time_uncertainty_ns
        return PuckPeripheralBinding(
            binding_id, puck_node_id, peripheral_node_id, peripheral.role,
            transport, routes, event_uncertainty, now_ns,
            puck.configuration_epoch, power_mode,
            "puck/endpoint identity profiles and control/data/event-time paths admitted",
        )


class ComputeFabricCoordinator:
    """Model-aware placement and fenced resource-reservation reference coordinator."""

    def __init__(self, *, fabric: SystemFabric,
                 broker: ComputePlacementBroker | None = None) -> None:
        if not isinstance(fabric, SystemFabric):
            raise ValueError("fabric must be SystemFabric")
        self.fabric = fabric
        self.broker = broker or ComputePlacementBroker()
        self._profiles: dict[str, ComputeNodeProfile] = {}
        self._resources: dict[str, ProviderResources] = {}
        self._residencies: dict[tuple[str, str, str], ModelResidency] = {}
        self._plans: dict[str, ComputeStagePlan] = {}
        self._reservations: dict[str, ComputeReservation] = {}
        self._receipt_ids: dict[str, str] = {}
        self._execution_states: dict[str, ExecutionState] = {}
        self._engine_load: dict[tuple[str, str], int] = {}
        self._memory_reserved: dict[tuple[str, str], int] = {}
        self._lock = threading.RLock()

    def register_endpoint(self, profile: ComputeNodeProfile,
                          resources: ProviderResources) -> None:
        if not isinstance(profile, ComputeNodeProfile) or not isinstance(resources, ProviderResources):
            raise ValueError("profile and resource snapshot must use declared contracts")
        if profile.node_id != resources.node_id:
            raise ValueError("profile and resource snapshot node IDs differ")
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
        with self._lock:
            prior = self._profiles[profile.node_id]
            if profile.configuration_epoch < prior.configuration_epoch:
                raise ValueError("compute configuration epoch cannot move backwards")
            self._profiles[profile.node_id] = profile
            self._resources[profile.node_id] = resources

    def register_model_residency(self, residency: ModelResidency) -> None:
        if not isinstance(residency, ModelResidency):
            raise ValueError("residency must use ModelResidency")
        with self._lock:
            profile = self._profiles.get(residency.node_id)
            if profile is None:
                raise ValueError("model residency endpoint is not registered")
            engine_ids = {x.engine_id for x in profile.accelerators}
            if not residency.engine_ids.issubset(engine_ids):
                raise ValueError("model residency refers to an unknown accelerator")
            if not any(pool.free_bytes >= residency.memory_bytes for pool in profile.memory_pools):
                raise ValueError("no declared memory pool can contain this model")
            key = (residency.node_id, residency.model_id, residency.model_version)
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
            for pool in profile.memory_pools:
                if not pool.is_fresh_at(now_ns):
                    continue
                if stage.required_memory_domain is not None and pool.domain is not stage.required_memory_domain:
                    continue
                if pool.free_bytes < stage.workload.memory_required_bytes + (residency.memory_bytes if residency else 0):
                    continue
                if _PRIVACY_RANK[pool.privacy_ceiling] < _PRIVACY_RANK[stage.workload.privacy_class]:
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
            if stage.stage_id in self._plans:
                raise ValueError("stage_id already has a compute plan")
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
                return self._reservations[reservation_id]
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
            required_bytes = stage.workload.memory_required_bytes + (residency.memory_bytes if residency else 0)
            if memory_load + required_bytes > pool.free_bytes:
                raise RuntimeError("memory reservation capacity was consumed before reservation")
            lease_epoch = profile.configuration_epoch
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
            previous = self._receipt_ids.get(receipt.receipt_id)
            if previous is not None:
                if previous != receipt.idempotency_key:
                    raise ValueError("receipt_id reused with conflicting idempotency key")
                return self._execution_states[receipt.reservation_id]
            reservation = self._reservations[receipt.reservation_id]
            if receipt.workload_id != reservation.workload_id or receipt.node_id != reservation.node_id:
                raise ValueError("provider receipt does not match reserved workload and node")
            if receipt.engine_id != reservation.engine_id:
                raise ValueError("provider receipt engine differs from reserved engine")
            if receipt.configuration_epoch != reservation.configuration_epoch or receipt.lease_epoch != reservation.lease_epoch:
                raise PermissionError("provider receipt has a stale compute configuration/lease epoch")
            if receipt.model_sha256 != reservation.model_sha256:
                raise ValueError("provider receipt model checkpoint hash mismatch")
            if now_ns >= reservation.expires_at_ns and receipt.kind not in {
                ProviderReceiptKind.SUCCEEDED, ProviderReceiptKind.FAILED, ProviderReceiptKind.UNKNOWN,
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
            self._receipt_ids[receipt.receipt_id] = receipt.idempotency_key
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
    "PuckPeripheralBinding", "PuckBindingManager", "ComputeFabricCoordinator",
]
