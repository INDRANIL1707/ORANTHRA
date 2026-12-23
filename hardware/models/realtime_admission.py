"""Evidence-aware resource-rate admission screen for ORANTHRA workloads.

This deterministic CPU reference model performs a long-run rate-envelope screen
only. It is not a scheduler, queue simulator, WCET estimator, deadline proof,
heterogeneous-SoC schedulability test, thermal solver, or safety mechanism.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable


QUALIFYING_EVIDENCE = {"MEASURED", "ANALYTICAL_BOUND"}
KNOWN_EVIDENCE = QUALIFYING_EVIDENCE | {"SIMULATED", "ASSUMED", "SOURCE_CLAIM"}


def _finite_nonnegative(value: float, name: str, *, allow_zero: bool = True) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number, not bool")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    if number < 0 or (number == 0 and not allow_zero):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be {qualifier}")
    return number


def _evidence(value: str, name: str) -> str:
    if value not in KNOWN_EVIDENCE:
        raise ValueError(f"{name} must be one of {sorted(KNOWN_EVIDENCE)}")
    return value


@dataclass(frozen=True)
class ResourceDemand:
    """Native resource quantity consumed by one task release.

    The model divides amount_per_release by the task's minimum inter-arrival time
    to obtain a sustained native-units/second rate. Examples of native units are
    nanoseconds of service, bytes transferred, or frames processed.
    """

    resource_id: str
    amount_per_release: float
    unit: str
    evidence_class: str

    def __post_init__(self) -> None:
        if not self.resource_id or not self.resource_id.strip():
            raise ValueError("resource_id must be non-empty")
        if not self.unit or not self.unit.strip():
            raise ValueError("unit must be non-empty")
        object.__setattr__(
            self, "amount_per_release",
            _finite_nonnegative(self.amount_per_release, "amount_per_release"),
        )
        _evidence(self.evidence_class, "evidence_class")


@dataclass(frozen=True)
class WorkloadTask:
    """Periodic or sporadic workload represented by a minimum inter-arrival."""

    task_id: str
    min_interarrival_s: float
    demands: tuple[ResourceDemand, ...]
    criticality: str = "BEST_EFFORT"
    optional: bool = True
    evidence_ref: str | None = None

    def __post_init__(self) -> None:
        if not self.task_id or not self.task_id.strip():
            raise ValueError("task_id must be non-empty")
        object.__setattr__(
            self, "min_interarrival_s",
            _finite_nonnegative(self.min_interarrival_s, "min_interarrival_s", allow_zero=False),
        )
        if not self.demands:
            raise ValueError("each workload task must declare at least one resource demand")
        if not isinstance(self.optional, bool):
            raise ValueError("optional must be a boolean")
        if self.evidence_ref is not None and not isinstance(self.evidence_ref, str):
            raise ValueError("evidence_ref must be a string or None")
        if self.criticality not in {
            "CONTROL_CRITICAL", "CAPTURE_DEADLINE", "INTERACTION_FRESHNESS",
            "BEST_EFFORT", "BACKGROUND",
        }:
            raise ValueError("unsupported criticality class")
        if not isinstance(self.demands, tuple):
            raise ValueError("demands must be an immutable tuple of ResourceDemand")
        ids = [d.resource_id for d in self.demands]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{self.task_id}: duplicate resource demand")


@dataclass(frozen=True)
class ResourceEnvelope:
    """Sustained resource service envelope in a declared operating corner.

    Capacity and overhead terms use unit per second. Reserved service is
    unavailable to application workloads.
    """

    resource_id: str
    unit: str
    capacity_per_second: float
    reserved_fraction: float
    fixed_overhead_per_second: float
    interference_allowance_per_second: float
    evidence_class: str
    operating_corner: str

    def __post_init__(self) -> None:
        if not self.resource_id or not self.resource_id.strip():
            raise ValueError("resource_id must be non-empty")
        if not self.unit or not self.unit.strip():
            raise ValueError("unit must be non-empty")
        if not self.operating_corner or not self.operating_corner.strip():
            raise ValueError("operating_corner must be non-empty")
        object.__setattr__(
            self, "capacity_per_second",
            _finite_nonnegative(self.capacity_per_second, "capacity_per_second", allow_zero=False),
        )
        object.__setattr__(
            self, "fixed_overhead_per_second",
            _finite_nonnegative(self.fixed_overhead_per_second, "fixed_overhead_per_second"),
        )
        object.__setattr__(
            self, "interference_allowance_per_second",
            _finite_nonnegative(
                self.interference_allowance_per_second, "interference_allowance_per_second"
            ),
        )
        reserve = _finite_nonnegative(self.reserved_fraction, "reserved_fraction")
        object.__setattr__(self, "reserved_fraction", reserve)
        if reserve >= 1:
            raise ValueError("reserved_fraction must be in [0, 1)")
        _evidence(self.evidence_class, "evidence_class")


@dataclass(frozen=True)
class AdmissionReport:
    status: str
    resource_results: tuple[dict, ...]
    unmodeled_resources: tuple[str, ...]
    evidence_complete: bool
    claims: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "resource_results": [dict(row) for row in self.resource_results],
            "unmodeled_resources": list(self.unmodeled_resources),
            "evidence_complete": self.evidence_complete,
            "claims": list(self.claims),
        }


def evaluate_rate_envelope(
    tasks: Iterable[WorkloadTask],
    envelopes: Iterable[ResourceEnvelope],
) -> AdmissionReport:
    """Compare sustained native-unit demand with each declared service envelope.

    Precedence, burst arrivals, queues, per-task deadlines, non-preemptive blocking,
    thermal dynamics, and cross-resource coupling are outside this function.
    MEASURED values are not WCET unless their measurement method establishes that.
    """
    task_list = tuple(tasks)
    envelope_list = tuple(envelopes)
    if not envelope_list and not task_list:
        raise ValueError("an idle rate screen still requires at least one resource envelope")
    if len({task.task_id for task in task_list}) != len(task_list):
        raise ValueError("task_id values must be unique")
    if len({env.resource_id for env in envelope_list}) != len(envelope_list):
        raise ValueError("resource_id values in envelopes must be unique")

    by_id = {env.resource_id: env for env in envelope_list}
    demand_rows: dict[str, list[tuple[str, float, str, bool, str]]] = {}
    evidence_complete = True
    missing: set[str] = set()

    for task in task_list:
        for demand in task.demands:
            env = by_id.get(demand.resource_id)
            if env is None:
                missing.add(demand.resource_id)
                evidence_complete = False
                continue
            if demand.unit != env.unit:
                raise ValueError(
                    f"{task.task_id}/{demand.resource_id}: demand unit {demand.unit!r} "
                    f"does not match envelope unit {env.unit!r}"
                )
            rate = demand.amount_per_release / task.min_interarrival_s
            demand_rows.setdefault(demand.resource_id, []).append(
                (task.task_id, rate, demand.evidence_class, task.optional, task.criticality)
            )
            if demand.evidence_class not in QUALIFYING_EVIDENCE:
                evidence_complete = False

    results = []
    overloaded = False
    for resource_id in sorted(by_id):
        env = by_id[resource_id]
        contributors = demand_rows.get(resource_id, [])
        offered = sum(row[1] for row in contributors)
        available = max(
            0.0,
            env.capacity_per_second * (1.0 - env.reserved_fraction)
            - env.fixed_overhead_per_second
            - env.interference_allowance_per_second,
        )
        margin = available - offered
        is_overloaded = offered > available + max(1e-12, abs(available) * 1e-12)
        overloaded = overloaded or is_overloaded
        if env.evidence_class not in QUALIFYING_EVIDENCE:
            evidence_complete = False
        results.append({
            "resource_id": resource_id,
            "native_quantity_unit": env.unit,
            "rate_unit": f"{env.unit}/s",
            "operating_corner": env.operating_corner,
            "capacity_per_second": env.capacity_per_second,
            "reserved_fraction": env.reserved_fraction,
            "fixed_overhead_per_second": env.fixed_overhead_per_second,
            "interference_allowance_per_second": env.interference_allowance_per_second,
            "available_service_per_second": available,
            "offered_demand_per_second": offered,
            "margin_per_second": margin,
            "utilization_of_available_service": None if available == 0 else offered / available,
            "overloaded": is_overloaded,
            "contributors": [
                {
                    "task_id": task_id,
                    "demand_per_second": rate,
                    "evidence_class": evidence,
                    "optional": optional,
                    "criticality": criticality,
                }
                for task_id, rate, evidence, optional, criticality in sorted(contributors)
            ],
        })

    if overloaded:
        status = "OVERLOADED_RATE_ENVELOPE"
    elif missing:
        status = "NOT_MODELED_RESOURCE"
    elif not evidence_complete:
        status = "CONDITIONAL_RATE_FEASIBLE_ASSUMPTIONS"
    else:
        status = "RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE"

    claims = (
        "Sustained native-unit demand was compared with the declared rate envelope only.",
        "This result is not a schedulability theorem or a per-task deadline guarantee.",
        "No WCET, queueing, burst, precedence, thermal-dynamics or safety claim is made.",
        "MEASURED evidence is not a worst-case bound unless its measurement method establishes one.",
        "Thermal and power coupling require separate qualified models and operating-corner evidence.",
    )
    return AdmissionReport(
        status=status,
        resource_results=tuple(results),
        unmodeled_resources=tuple(sorted(missing)),
        evidence_complete=evidence_complete,
        claims=claims,
    )
