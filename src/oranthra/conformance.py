"""Interface conformance, reproducible experiment manifests and a virtual-bus simulator.

These are deterministic software reference tools. They do not model physical
device timing accurately without calibrated inputs and must not be used as
measured hardware latency or model-accuracy results.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import random
import re
from typing import Sequence


def _canonical(value) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("value must be finite canonical JSON") from exc


def _sha256_hex(value: str, field_name: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError(f"{field_name} must be a lowercase SHA-256 digest")
    return value


class ConformanceStatus(str, Enum):
    ACCEPTED = "accepted"
    CONTRACT_MISMATCH = "contract_mismatch"
    ABI_MISMATCH = "abi_mismatch"
    CAPABILITY_MISSING = "capability_missing"
    CLOCK_DOMAIN_MISMATCH = "clock_domain_mismatch"
    CLOCK_UNCERTAIN = "clock_uncertain"
    PAYLOAD_TOO_LARGE = "payload_too_large"
    PAYLOAD_HASH_MISMATCH = "payload_hash_mismatch"


@dataclass(frozen=True)
class InterfaceContract:
    contract_id: str
    schema_version: str
    abi_major: int
    minimum_abi_minor: int
    required_capabilities: frozenset[str]
    allowed_clock_domains: frozenset[str]
    max_payload_bytes: int
    max_clock_uncertainty_ns: int

    def __post_init__(self) -> None:
        if not self.contract_id.strip() or not self.schema_version.strip():
            raise ValueError("contract_id and schema_version are required")
        if self.abi_major < 0 or self.minimum_abi_minor < 0:
            raise ValueError("ABI version values must be non-negative")
        if not self.required_capabilities or any(not x.strip() for x in self.required_capabilities):
            raise ValueError("required_capabilities must be non-empty")
        if not self.allowed_clock_domains or any(not x.strip() for x in self.allowed_clock_domains):
            raise ValueError("allowed_clock_domains must be non-empty")
        if self.max_payload_bytes < 1 or self.max_clock_uncertainty_ns < 0:
            raise ValueError("payload and clock uncertainty limits are invalid")

    @property
    def sha256(self) -> str:
        body = {
            "contract_id": self.contract_id, "schema_version": self.schema_version,
            "abi_major": self.abi_major, "minimum_abi_minor": self.minimum_abi_minor,
            "required_capabilities": sorted(self.required_capabilities),
            "allowed_clock_domains": sorted(self.allowed_clock_domains),
            "max_payload_bytes": self.max_payload_bytes,
            "max_clock_uncertainty_ns": self.max_clock_uncertainty_ns,
        }
        return hashlib.sha256(_canonical(body)).hexdigest()


@dataclass(frozen=True)
class InterfaceMessage:
    case_id: str
    contract_id: str
    schema_version: str
    abi_major: int
    abi_minor: int
    source_id: str
    target_id: str
    message_id: str
    sequence: int
    timestamp_ns: int
    timestamp_uncertainty_ns: int
    clock_domain: str
    capabilities: frozenset[str]
    payload: bytes
    payload_sha256: str

    @classmethod
    def create(
        cls, *, case_id: str, contract_id: str, schema_version: str, abi_major: int, abi_minor: int,
        source_id: str, target_id: str, message_id: str, sequence: int, timestamp_ns: int,
        timestamp_uncertainty_ns: int, clock_domain: str, capabilities: frozenset[str], payload: bytes,
    ) -> "InterfaceMessage":
        return cls(case_id, contract_id, schema_version, abi_major, abi_minor, source_id, target_id,
                   message_id, sequence, timestamp_ns, timestamp_uncertainty_ns, clock_domain,
                   capabilities, payload, hashlib.sha256(payload).hexdigest())

    def __post_init__(self) -> None:
        for name in ("case_id", "contract_id", "schema_version", "source_id", "target_id",
                     "message_id", "clock_domain"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if self.abi_major < 0 or self.abi_minor < 0 or self.sequence < 0:
            raise ValueError("ABI and sequence values must be non-negative")
        if self.timestamp_ns < 0 or self.timestamp_uncertainty_ns < 0:
            raise ValueError("timestamp and uncertainty must be non-negative")
        if not isinstance(self.payload, bytes):
            raise ValueError("payload must be bytes")
        _sha256_hex(self.payload_sha256, "payload_sha256")


@dataclass(frozen=True)
class ConformanceResult:
    case_id: str
    status: ConformanceStatus
    contract_sha256: str
    payload_sha256: str
    reason: str


def validate_interface_message(contract: InterfaceContract, message: InterfaceMessage) -> ConformanceResult:
    """Validate envelope/version/capability/clock/length/hash before dispatch."""
    status, reason = ConformanceStatus.ACCEPTED, "interface contract satisfied"
    if message.contract_id != contract.contract_id or message.schema_version != contract.schema_version:
        status, reason = ConformanceStatus.CONTRACT_MISMATCH, "contract ID or schema version mismatch"
    elif message.abi_major != contract.abi_major or message.abi_minor < contract.minimum_abi_minor:
        status, reason = ConformanceStatus.ABI_MISMATCH, "ABI version is incompatible"
    elif not contract.required_capabilities.issubset(message.capabilities):
        status, reason = ConformanceStatus.CAPABILITY_MISSING, "required message capabilities are missing"
    elif message.clock_domain not in contract.allowed_clock_domains:
        status, reason = ConformanceStatus.CLOCK_DOMAIN_MISMATCH, "clock domain is not allowed by contract"
    elif message.timestamp_uncertainty_ns > contract.max_clock_uncertainty_ns:
        status, reason = ConformanceStatus.CLOCK_UNCERTAIN, "timestamp uncertainty exceeds contract limit"
    elif len(message.payload) > contract.max_payload_bytes:
        status, reason = ConformanceStatus.PAYLOAD_TOO_LARGE, "payload exceeds contract budget"
    elif hashlib.sha256(message.payload).hexdigest() != message.payload_sha256:
        status, reason = ConformanceStatus.PAYLOAD_HASH_MISMATCH, "payload digest does not match bytes"
    return ConformanceResult(message.case_id, status, contract.sha256,
                             hashlib.sha256(message.payload).hexdigest(), reason)


@dataclass(frozen=True)
class ExperimentManifest:
    experiment_id: str
    hypothesis: str
    method_version: str
    code_revision: str
    dataset_manifest_sha256: str
    permission_reference: str
    allowed_purpose: str
    seeds: tuple[int, ...]
    metrics: tuple[str, ...]
    environment: tuple[tuple[str, str], ...]
    preregistration_reference: str
    created_at_ns: int

    def __post_init__(self) -> None:
        for name in ("experiment_id", "hypothesis", "method_version", "permission_reference",
                     "allowed_purpose", "preregistration_reference"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", self.code_revision) is None:
            raise ValueError("code_revision must be a lowercase Git commit hash (40 or 64 hex chars)")
        _sha256_hex(self.dataset_manifest_sha256, "dataset_manifest_sha256")
        if self.created_at_ns < 0:
            raise ValueError("created_at_ns must be non-negative")
        if not self.seeds or any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in self.seeds):
            raise ValueError("seeds must be non-empty non-negative integers")
        if len(set(self.seeds)) != len(self.seeds):
            raise ValueError("seeds must be unique")
        if not self.metrics or any(not x.strip() for x in self.metrics) or len(set(self.metrics)) != len(self.metrics):
            raise ValueError("metrics must be unique non-empty names")
        if not self.environment or any(not k.strip() or not v.strip() for k, v in self.environment):
            raise ValueError("environment must have non-empty key/value pairs")
        if len({k for k, _ in self.environment}) != len(self.environment):
            raise ValueError("environment keys must be unique")

    @property
    def sha256(self) -> str:
        body = {
            "experiment_id": self.experiment_id, "hypothesis": self.hypothesis,
            "method_version": self.method_version, "code_revision": self.code_revision,
            "dataset_manifest_sha256": self.dataset_manifest_sha256,
            "permission_reference": self.permission_reference, "allowed_purpose": self.allowed_purpose,
            "seeds": list(self.seeds), "metrics": list(self.metrics),
            "environment": {k: v for k, v in self.environment},
            "preregistration_reference": self.preregistration_reference, "created_at_ns": self.created_at_ns,
        }
        return hashlib.sha256(_canonical(body)).hexdigest()

    def export_json(self) -> str:
        return _canonical({
            "experiment_id": self.experiment_id, "hypothesis": self.hypothesis,
            "method_version": self.method_version, "code_revision": self.code_revision,
            "dataset_manifest_sha256": self.dataset_manifest_sha256,
            "permission_reference": self.permission_reference, "allowed_purpose": self.allowed_purpose,
            "seeds": list(self.seeds), "metrics": list(self.metrics),
            "environment": {k: v for k, v in self.environment},
            "preregistration_reference": self.preregistration_reference,
            "created_at_ns": self.created_at_ns, "manifest_sha256": self.sha256,
        }).decode("utf-8")


@dataclass(frozen=True)
class ExperimentRun:
    run_id: str
    manifest_sha256: str
    code_revision: str
    dataset_manifest_sha256: str
    seed: int
    metrics: tuple[tuple[str, float], ...]
    artifact_sha256: str
    started_at_ns: int
    finished_at_ns: int

    def __post_init__(self) -> None:
        if not self.run_id.strip():
            raise ValueError("run_id is required")
        _sha256_hex(self.manifest_sha256, "manifest_sha256")
        _sha256_hex(self.dataset_manifest_sha256, "dataset_manifest_sha256")
        _sha256_hex(self.artifact_sha256, "artifact_sha256")
        if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", self.code_revision) is None:
            raise ValueError("code_revision must be a lowercase Git commit hash")
        if self.seed < 0 or self.started_at_ns < 0 or self.finished_at_ns < self.started_at_ns:
            raise ValueError("seed or run time interval is invalid")
        if not self.metrics or len({k for k, _ in self.metrics}) != len(self.metrics):
            raise ValueError("run metrics must be non-empty with unique names")
        for name, value in self.metrics:
            if not name.strip() or not math.isfinite(value):
                raise ValueError("metric names must be non-empty and metric values finite")


class ExperimentLedger:
    """Bind each run to the preregistered manifest, source revision and dataset digest."""
    def __init__(self, manifest: ExperimentManifest):
        self.manifest = manifest
        self.runs: dict[str, ExperimentRun] = {}
        self.used_seeds: set[int] = set()

    def record(self, run: ExperimentRun) -> None:
        if run.run_id in self.runs:
            raise ValueError("duplicate run_id")
        if run.manifest_sha256 != self.manifest.sha256:
            raise ValueError("run manifest hash does not match the preregistered experiment")
        if run.code_revision != self.manifest.code_revision:
            raise ValueError("run code revision differs from the preregistered revision")
        if run.dataset_manifest_sha256 != self.manifest.dataset_manifest_sha256:
            raise ValueError("run dataset manifest differs from preregistered data")
        if run.seed not in self.manifest.seeds:
            raise ValueError("run seed is not listed in the experiment manifest")
        if run.seed in self.used_seeds:
            raise ValueError("experiment seed has already been used")
        if set(dict(run.metrics)) != set(self.manifest.metrics):
            raise ValueError("run metrics do not match preregistered metrics")
        self.runs[run.run_id] = run
        self.used_seeds.add(run.seed)

    @property
    def sha256(self) -> str:
        rows = []
        for run in sorted(self.runs.values(), key=lambda item: item.run_id):
            rows.append({
                "run_id": run.run_id, "manifest_sha256": run.manifest_sha256,
                "code_revision": run.code_revision, "dataset_manifest_sha256": run.dataset_manifest_sha256,
                "seed": run.seed, "metrics": dict(run.metrics), "artifact_sha256": run.artifact_sha256,
                "started_at_ns": run.started_at_ns, "finished_at_ns": run.finished_at_ns,
            })
        return hashlib.sha256(_canonical({"manifest_sha256": self.manifest.sha256, "runs": rows})).hexdigest()

    def export_json(self) -> str:
        return _canonical({
            "manifest": json.loads(self.manifest.export_json()),
            "runs": [
                {
                    "run_id": r.run_id, "manifest_sha256": r.manifest_sha256,
                    "code_revision": r.code_revision, "dataset_manifest_sha256": r.dataset_manifest_sha256,
                    "seed": r.seed, "metrics": dict(r.metrics), "artifact_sha256": r.artifact_sha256,
                    "started_at_ns": r.started_at_ns, "finished_at_ns": r.finished_at_ns,
                }
                for r in sorted(self.runs.values(), key=lambda item: item.run_id)
            ],
            "ledger_sha256": self.sha256,
        }).decode("utf-8")


class VirtualEventStatus(str, Enum):
    ACCEPTED = "accepted"
    INVALID_BUS = "invalid_bus"
    CLOCK_DOMAIN_MISMATCH = "clock_domain_mismatch"
    CLOCK_UNCERTAIN = "clock_uncertain"
    INVALID_TIME = "invalid_time"
    PAYLOAD_TOO_LARGE = "payload_too_large"
    BACKPRESSURE = "backpressure"


@dataclass(frozen=True)
class VirtualBusSpec:
    bus_id: str
    clock_domain: str
    clock_offset_ns: int
    max_clock_uncertainty_ns: int
    service_time_ns: int
    max_pending_events: int
    max_payload_bytes: int
    jitter_bound_ns: int = 0

    def __post_init__(self) -> None:
        if not self.bus_id.strip() or not self.clock_domain.strip():
            raise ValueError("bus_id and clock_domain are required")
        if self.max_clock_uncertainty_ns < 0 or self.service_time_ns < 1 or self.max_pending_events < 1 or self.max_payload_bytes < 1 or self.jitter_bound_ns < 0:
            raise ValueError("virtual bus limits are invalid")


@dataclass(frozen=True)
class VirtualEvent:
    event_id: str
    bus_id: str
    sequence: int
    source_timestamp_ns: int
    timestamp_uncertainty_ns: int
    clock_domain: str
    payload_bytes: int

    def __post_init__(self) -> None:
        if not self.event_id.strip() or not self.bus_id.strip() or not self.clock_domain.strip():
            raise ValueError("event, bus and clock IDs are required")
        if self.sequence < 0 or self.source_timestamp_ns < 0 or self.timestamp_uncertainty_ns < 0 or self.payload_bytes < 0:
            raise ValueError("event sequence/time/payload values must be non-negative")


@dataclass(frozen=True)
class VirtualEventResult:
    event_id: str
    bus_id: str
    status: VirtualEventStatus
    arrival_ns: int | None
    dispatch_start_ns: int | None
    completion_ns: int | None
    queue_wait_ns: int | None
    pending_at_arrival: int
    reason: str


class VirtualBusSimulator:
    """Seeded discrete-event model for bounded multi-bus ingress, not hardware timing."""
    def __init__(self, buses: Sequence[VirtualBusSpec], *, seed: int):
        if not buses or len({bus.bus_id for bus in buses}) != len(buses):
            raise ValueError("virtual bus set must be non-empty with unique IDs")
        self.buses = {bus.bus_id: bus for bus in buses}
        self.seed = seed

    def run(self, events: Sequence[VirtualEvent]) -> list[VirtualEventResult]:
        rng = random.Random(self.seed)
        prepared = []
        for event in events:
            bus = self.buses.get(event.bus_id)
            if bus is None:
                prepared.append((None, event, None, VirtualEventStatus.INVALID_BUS, "bus is not configured"))
                continue
            if event.clock_domain != bus.clock_domain:
                prepared.append((bus, event, None, VirtualEventStatus.CLOCK_DOMAIN_MISMATCH, "event clock domain mismatch"))
                continue
            if event.timestamp_uncertainty_ns > bus.max_clock_uncertainty_ns:
                prepared.append((bus, event, None, VirtualEventStatus.CLOCK_UNCERTAIN, "timestamp uncertainty exceeds budget"))
                continue
            jitter = rng.randint(-bus.jitter_bound_ns, bus.jitter_bound_ns) if bus.jitter_bound_ns else 0
            arrival = event.source_timestamp_ns + bus.clock_offset_ns + jitter
            if arrival < 0:
                prepared.append((bus, event, None, VirtualEventStatus.INVALID_TIME, "mapped event time is negative"))
                continue
            prepared.append((bus, event, arrival, None, ""))
        prepared.sort(key=lambda row: (
            math.inf if row[2] is None else row[2],
            "" if row[0] is None else row[0].bus_id,
            row[1].sequence, row[1].event_id,
        ))
        in_flight: dict[str, list[int]] = {bus_id: [] for bus_id in self.buses}
        next_free: dict[str, int] = {bus_id: 0 for bus_id in self.buses}
        results = []
        for bus, event, arrival, error_status, error_reason in prepared:
            if error_status is not None:
                results.append(VirtualEventResult(event.event_id, event.bus_id, error_status, arrival,
                                                  None, None, None, 0, error_reason))
                continue
            assert bus is not None and arrival is not None
            if event.payload_bytes > bus.max_payload_bytes:
                results.append(VirtualEventResult(event.event_id, event.bus_id, VirtualEventStatus.PAYLOAD_TOO_LARGE,
                                                  arrival, None, None, None, 0, "payload exceeds virtual bus budget"))
                continue
            pending = in_flight[bus.bus_id]
            pending[:] = [finish for finish in pending if finish > arrival]
            if len(pending) >= bus.max_pending_events:
                results.append(VirtualEventResult(event.event_id, event.bus_id, VirtualEventStatus.BACKPRESSURE,
                                                  arrival, None, None, None, len(pending), "pending event budget is full"))
                continue
            start = max(arrival, next_free[bus.bus_id])
            completion = start + bus.service_time_ns
            pending.append(completion)
            next_free[bus.bus_id] = completion
            results.append(VirtualEventResult(event.event_id, event.bus_id, VirtualEventStatus.ACCEPTED,
                                              arrival, start, completion, start-arrival, len(pending)-1,
                                              "accepted by virtual service model"))
        return results


def latency_percentiles(results: Sequence[VirtualEventResult]) -> dict[str, int | None]:
    """Nearest-rank p50/p95/p99 of accepted queue waits, in nanoseconds."""
    values = sorted(r.queue_wait_ns for r in results if r.status is VirtualEventStatus.ACCEPTED and r.queue_wait_ns is not None)
    if not values:
        return {"p50_ns": None, "p95_ns": None, "p99_ns": None}
    def nearest_rank(percent: float) -> int:
        return int(values[max(0, math.ceil(percent * len(values)) - 1)])
    return {"p50_ns": nearest_rank(0.50), "p95_ns": nearest_rank(0.95), "p99_ns": nearest_rank(0.99)}
