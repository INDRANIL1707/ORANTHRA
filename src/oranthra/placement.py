"""Policy-first compute placement proposals for the ORANTHRA runtime.

The broker evaluates R0/R1/R2/remote candidates using measured or explicitly
qualified profiles, secure data/event-time routes, privacy and resource budgets.
It never dispatches work, transfers data, grants permission, or executes effects.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
import math
from types import MappingProxyType
from typing import Mapping, Sequence

from .os_layer import PrivacyClass
from .system_fabric import ComputeTier, ConnectivityPlane, SystemFabric


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _uint(value: int, name: str, *, allow_zero: bool = True) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if allow_zero else 1):
        raise ValueError(f"{name} must be a valid non-negative integer")


class LocalityPolicy(str, Enum):
    SAME_DEVICE = "same_device"
    OWNER_DOMAIN = "owner_domain"
    NEARBY_ONLY = "nearby_only"
    ANY_TRUSTED = "any_trusted"


class ProfileEvidence(str, Enum):
    ASSUMED = "assumed"
    PROFILED = "profiled"
    MEASURED = "measured"


class EffectClass(str, Enum):
    PURE = "pure"
    PROPOSE_STATE_DELTA = "propose_state_delta"
    PROPOSE_INTENT = "propose_intent"
    REQUEST_AUTHORIZATION = "request_authorization"


class PlacementStatus(str, Enum):
    PROPOSED_MEASURED = "proposed_measured"
    PROPOSED_PROFILED = "proposed_profiled"
    PROVISIONAL = "provisional"
    NO_FEASIBLE_TARGET = "no_feasible_target"
    EXPIRED = "expired"


@dataclass(frozen=True)
class RuntimeProfile:
    kernel_id: str
    p50_runtime_ns: int
    p95_runtime_ns: int
    energy_uj: int
    memory_required_bytes: int
    average_power_mw: int
    thermal_rise_millic: int
    evidence: ProfileEvidence
    profiled_at_ns: int
    valid_for_ns: int

    def __post_init__(self) -> None:
        _text(self.kernel_id, "kernel_id")
        for name in (
            "p50_runtime_ns", "p95_runtime_ns", "energy_uj",
            "memory_required_bytes", "average_power_mw", "thermal_rise_millic",
            "profiled_at_ns",
        ):
            _uint(getattr(self, name), name)
        _uint(self.valid_for_ns, "valid_for_ns", allow_zero=False)
        if self.p50_runtime_ns < 1 or self.p95_runtime_ns < self.p50_runtime_ns:
            raise ValueError("runtime profile requires 0 < p50 <= p95")
        if self.memory_required_bytes < 1:
            raise ValueError("memory_required_bytes must be positive")
        if not isinstance(self.evidence, ProfileEvidence):
            raise ValueError("evidence must be a ProfileEvidence")

    def is_fresh_at(self, now_ns: int) -> bool:
        return self.profiled_at_ns <= now_ns and now_ns - self.profiled_at_ns <= self.valid_for_ns


@dataclass(frozen=True)
class ProviderResources:
    node_id: str
    free_memory_bytes: int
    power_headroom_mw: int
    thermal_headroom_millic: int
    active_jobs: int
    max_concurrent_jobs: int
    queue_delay_p95_ns: int
    observed_at_ns: int
    valid_for_ns: int
    kernel_profiles: Mapping[str, RuntimeProfile]

    def __post_init__(self) -> None:
        _text(self.node_id, "node_id")
        for name in (
            "free_memory_bytes", "power_headroom_mw", "thermal_headroom_millic",
            "active_jobs", "queue_delay_p95_ns", "observed_at_ns",
        ):
            _uint(getattr(self, name), name)
        _uint(self.max_concurrent_jobs, "max_concurrent_jobs", allow_zero=False)
        _uint(self.valid_for_ns, "valid_for_ns", allow_zero=False)
        if self.active_jobs > self.max_concurrent_jobs:
            raise ValueError("active_jobs cannot exceed max_concurrent_jobs")
        if not isinstance(self.kernel_profiles, Mapping):
            raise ValueError("kernel_profiles must be a mapping")
        copied = dict(self.kernel_profiles)
        for key, profile in copied.items():
            if not isinstance(profile, RuntimeProfile) or key != profile.kernel_id:
                raise ValueError("kernel_profiles keys must match RuntimeProfile.kernel_id")
        object.__setattr__(self, "kernel_profiles", MappingProxyType(copied))

    def is_fresh_at(self, now_ns: int) -> bool:
        return self.observed_at_ns <= now_ns and now_ns - self.observed_at_ns <= self.valid_for_ns


@dataclass(frozen=True)
class ComputeWorkload:
    workload_id: str
    kernel_id: str
    source_node_id: str
    owner_domain: str
    required_capabilities: frozenset[str]
    privacy_class: PrivacyClass
    locality: LocalityPolicy
    input_bytes: int
    output_bytes: int
    created_at_ns: int
    deadline_ns: int
    memory_required_bytes: int
    allow_remote: bool = False
    remote_consent_ref: str | None = None
    max_energy_uj: int | None = None
    max_p95_latency_ns: int | None = None
    hard_deadline: bool = True
    require_measured_profile: bool = False
    effect_class: EffectClass = EffectClass.PURE

    def __post_init__(self) -> None:
        for name in ("workload_id", "kernel_id", "source_node_id", "owner_domain"):
            _text(getattr(self, name), name)
        if not isinstance(self.privacy_class, PrivacyClass):
            raise ValueError("privacy_class must be a PrivacyClass")
        if not isinstance(self.locality, LocalityPolicy):
            raise ValueError("locality must be a LocalityPolicy")
        if not isinstance(self.effect_class, EffectClass):
            raise ValueError("effect_class must be an EffectClass")
        if isinstance(self.required_capabilities, str):
            raise ValueError("required_capabilities must be a collection, not a string")
        caps = frozenset(self.required_capabilities)
        if any(not isinstance(x, str) or not x.strip() for x in caps):
            raise ValueError("required_capabilities must contain non-empty strings")
        object.__setattr__(self, "required_capabilities", caps)
        for name in (
            "input_bytes", "output_bytes", "created_at_ns", "deadline_ns",
            "memory_required_bytes",
        ):
            _uint(getattr(self, name), name)
        if self.memory_required_bytes < 1 or self.deadline_ns <= self.created_at_ns:
            raise ValueError("memory must be positive and deadline must follow creation")
        for name in ("allow_remote", "hard_deadline", "require_measured_profile"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be boolean")
        for name in ("max_energy_uj", "max_p95_latency_ns"):
            value = getattr(self, name)
            if value is not None:
                _uint(value, name, allow_zero=False)
        if self.remote_consent_ref is not None:
            _text(self.remote_consent_ref, "remote_consent_ref")
        if self.allow_remote and self.locality in {LocalityPolicy.SAME_DEVICE, LocalityPolicy.NEARBY_ONLY}:
            raise ValueError("allow_remote conflicts with SAME_DEVICE/NEARBY_ONLY locality")


@dataclass(frozen=True)
class PlacementWeights:
    latency: float = 0.55
    energy: float = 0.15
    memory_pressure: float = 0.10
    locality: float = 0.10
    evidence: float = 0.10

    def __post_init__(self) -> None:
        values = (self.latency, self.energy, self.memory_pressure, self.locality, self.evidence)
        if any(not math.isfinite(x) or x < 0 for x in values) or sum(values) <= 0:
            raise ValueError("placement weights must be finite, non-negative and not all zero")


@dataclass(frozen=True)
class CandidateAssessment:
    node_id: str
    feasible: bool
    reasons: tuple[str, ...]
    profile_evidence: ProfileEvidence | None
    queue_delay_p95_ns: int | None
    transfer_p95_ns: int | None
    compute_p95_ns: int | None
    total_p95_ns: int | None
    estimated_energy_uj: float | None
    score: float | None = None


@dataclass(frozen=True)
class PlacementDecision:
    workload_id: str
    status: PlacementStatus
    selected_node_id: str | None
    proposed_at_ns: int
    reason: str
    candidates: tuple[CandidateAssessment, ...]

    def __post_init__(self) -> None:
        if self.status in {
            PlacementStatus.PROPOSED_MEASURED,
            PlacementStatus.PROPOSED_PROFILED,
            PlacementStatus.PROVISIONAL,
        } and self.selected_node_id is None:
            raise ValueError("a proposed placement requires selected_node_id")
        if self.status in {PlacementStatus.NO_FEASIBLE_TARGET, PlacementStatus.EXPIRED} and self.selected_node_id is not None:
            raise ValueError("a failed/expired decision cannot select a target")


_PRIVACY_RANK = {
    PrivacyClass.PUBLIC: 0,
    PrivacyClass.PERSONAL: 1,
    PrivacyClass.SENSITIVE: 2,
    PrivacyClass.BIOMETRIC: 3,
    PrivacyClass.SAFETY_CRITICAL: 4,
}
_TIER_COST = {
    ComputeTier.R0_PERSONAL: 0.0,
    ComputeTier.R1_PORTABLE: 0.25,
    ComputeTier.R2_STATIONARY: 0.55,
    ComputeTier.REMOTE: 1.0,
}


class ComputePlacementBroker:
    """Propose a feasible compute location; never dispatch or execute the task."""

    def __init__(self, *, weights: PlacementWeights | None = None) -> None:
        self.weights = weights or PlacementWeights()

    def plan(
        self,
        workload: ComputeWorkload,
        providers: Sequence[ProviderResources],
        *,
        fabric: SystemFabric,
        now_ns: int,
    ) -> PlacementDecision:
        if not isinstance(workload, ComputeWorkload):
            raise ValueError("workload must be a ComputeWorkload")
        if not isinstance(fabric, SystemFabric):
            raise ValueError("fabric must be a SystemFabric")
        _uint(now_ns, "now_ns")
        if now_ns >= workload.deadline_ns:
            return PlacementDecision(
                workload.workload_id, PlacementStatus.EXPIRED, None, now_ns,
                "workload deadline has elapsed; no placement proposed", (),
            )
        source = fabric.get_node(workload.source_node_id)
        if source is None or not fabric.node_is_eligible(workload.source_node_id, now_ns=now_ns):
            return PlacementDecision(
                workload.workload_id, PlacementStatus.NO_FEASIBLE_TARGET, None, now_ns,
                "source endpoint is not currently trusted and live", (),
            )
        if source.owner_domain != workload.owner_domain:
            return PlacementDecision(
                workload.workload_id, PlacementStatus.NO_FEASIBLE_TARGET, None, now_ns,
                "workload owner_domain does not match source endpoint", (),
            )

        provider_by_node: dict[str, ProviderResources] = {}
        for provider in providers:
            if not isinstance(provider, ProviderResources):
                raise ValueError("providers must contain ProviderResources")
            if provider.node_id in provider_by_node:
                raise ValueError("provider resource snapshots must have unique node_id values")
            provider_by_node[provider.node_id] = provider

        raw: list[tuple[CandidateAssessment, ProviderResources, ComputeTier | None]] = []
        remaining_ns = workload.deadline_ns - now_ns
        for node in fabric.nodes():
            resources = provider_by_node.get(node.node_id)
            reasons: list[str] = []
            profile: RuntimeProfile | None = None
            queue_ns: int | None = None
            transfer_ns: int | None = None
            compute_ns: int | None = None
            total_ns: int | None = None
            energy_uj: float | None = None
            evidence: ProfileEvidence | None = None

            if not node.is_live_at(now_ns):
                reasons.append("endpoint_identity_or_heartbeat_not_live")
            if node.owner_domain != workload.owner_domain:
                reasons.append("owner_domain_mismatch")
            if not workload.required_capabilities.issubset(node.capabilities):
                reasons.append("required_capability_missing")
            if _PRIVACY_RANK[node.max_processing_privacy] < _PRIVACY_RANK[workload.privacy_class]:
                reasons.append("privacy_clearance_insufficient")

            remote = node.tier is ComputeTier.REMOTE
            if remote:
                if not workload.allow_remote:
                    reasons.append("remote_execution_not_permitted")
                if workload.locality is not LocalityPolicy.ANY_TRUSTED:
                    reasons.append("locality_policy_excludes_remote")
                if workload.remote_consent_ref is None:
                    reasons.append("explicit_remote_consent_reference_required")
                if workload.privacy_class is PrivacyClass.SAFETY_CRITICAL:
                    reasons.append("safety_critical_workload_cannot_be_remote")
            if workload.locality is LocalityPolicy.SAME_DEVICE and node.node_id != workload.source_node_id:
                reasons.append("same_device_policy")
            if workload.locality is LocalityPolicy.OWNER_DOMAIN and remote:
                reasons.append("owner_domain_policy_excludes_remote")
            if workload.locality is LocalityPolicy.NEARBY_ONLY and node.tier not in {
                ComputeTier.R0_PERSONAL, ComputeTier.R1_PORTABLE,
            }:
                reasons.append("nearby_only_policy")

            if resources is None:
                reasons.append("provider_resource_snapshot_missing")
            else:
                if not resources.is_fresh_at(now_ns):
                    reasons.append("provider_resource_snapshot_stale")
                if resources.active_jobs >= resources.max_concurrent_jobs:
                    reasons.append("concurrency_capacity_exhausted")
                profile = resources.kernel_profiles.get(workload.kernel_id)
                if profile is None:
                    reasons.append("kernel_profile_missing")
                else:
                    evidence = profile.evidence
                    if not profile.is_fresh_at(now_ns):
                        reasons.append("kernel_profile_stale")
                    if workload.require_measured_profile and evidence is not ProfileEvidence.MEASURED:
                        reasons.append("measured_profile_required")
                    if workload.hard_deadline and evidence is ProfileEvidence.ASSUMED:
                        reasons.append("hard_deadline_requires_profiled_or_measured_runtime")
                    memory_need = max(workload.memory_required_bytes, profile.memory_required_bytes)
                    if memory_need > resources.free_memory_bytes:
                        reasons.append("memory_capacity_insufficient")
                    if profile.average_power_mw > resources.power_headroom_mw:
                        reasons.append("power_headroom_insufficient")
                    if profile.thermal_rise_millic > resources.thermal_headroom_millic:
                        reasons.append("thermal_headroom_insufficient")
                    if workload.max_energy_uj is not None and profile.energy_uj > workload.max_energy_uj:
                        reasons.append("compute_energy_budget_exceeded")
                    queue_ns = resources.queue_delay_p95_ns
                    compute_ns = profile.p95_runtime_ns

            if profile is not None and resources is not None:
                if node.node_id == workload.source_node_id:
                    transfer_ns = 0
                    transfer_energy = 0.0
                else:
                    up = fabric.route(
                        workload.source_node_id, node.node_id,
                        plane=ConnectivityPlane.DATA, payload_bytes=workload.input_bytes,
                        now_ns=now_ns,
                    )
                    down = fabric.route(
                        node.node_id, workload.source_node_id,
                        plane=ConnectivityPlane.DATA, payload_bytes=workload.output_bytes,
                        now_ns=now_ns,
                    )
                    event_time = fabric.route(
                        workload.source_node_id, node.node_id,
                        plane=ConnectivityPlane.EVENT_TIME, payload_bytes=512,
                        now_ns=now_ns,
                    )
                    if up.route is None:
                        reasons.append("input_data_route_unavailable:" + up.reason)
                    if down.route is None:
                        reasons.append("result_data_route_unavailable:" + down.reason)
                    if event_time.route is None:
                        reasons.append("event_time_route_unavailable:" + event_time.reason)
                    if up.route is not None and down.route is not None and event_time.route is not None:
                        transfer_ns = up.route.latency_p95_ns + down.route.latency_p95_ns + event_time.route.latency_p95_ns
                        transfer_energy = up.route.energy_uj + down.route.energy_uj + event_time.route.energy_uj
                    else:
                        transfer_ns = None
                        transfer_energy = 0.0
                if transfer_ns is not None and queue_ns is not None and compute_ns is not None:
                    total_ns = queue_ns + transfer_ns + compute_ns
                    energy_uj = float(profile.energy_uj) + transfer_energy
                    if total_ns > remaining_ns:
                        reasons.append("end_to_end_p95_exceeds_remaining_deadline")
                    if workload.max_p95_latency_ns is not None and total_ns > workload.max_p95_latency_ns:
                        reasons.append("end_to_end_p95_exceeds_workload_latency_budget")
                    if workload.max_energy_uj is not None and energy_uj > workload.max_energy_uj:
                        reasons.append("total_energy_budget_exceeded")

            assessment = CandidateAssessment(
                node_id=node.node_id,
                feasible=not reasons,
                reasons=tuple(reasons),
                profile_evidence=evidence,
                queue_delay_p95_ns=queue_ns,
                transfer_p95_ns=transfer_ns,
                compute_p95_ns=compute_ns,
                total_p95_ns=total_ns,
                estimated_energy_uj=energy_uj,
            )
            raw.append((assessment, resources, node.tier if node else None))

        feasible = [item for item in raw if item[0].feasible]
        if not feasible:
            candidates = tuple(item[0] for item in sorted(raw, key=lambda x: x[0].node_id))
            return PlacementDecision(
                workload.workload_id, PlacementStatus.NO_FEASIBLE_TARGET, None, now_ns,
                "no candidate satisfies endpoint, privacy, locality, connectivity and resource constraints; no remote fallback was attempted",
                candidates,
            )

        energy_scale = float(workload.max_energy_uj or max(
            1.0, max(item[0].estimated_energy_uj or 0.0 for item in feasible)
        ))
        latency_scale = float(workload.max_p95_latency_ns or remaining_ns)
        scored: list[CandidateAssessment] = []
        for assessment, resources, tier in raw:
            if not assessment.feasible:
                scored.append(assessment)
                continue
            assert resources is not None and tier is not None
            assert assessment.total_p95_ns is not None and assessment.estimated_energy_uj is not None
            memory_need = max(
                workload.memory_required_bytes,
                resources.kernel_profiles[workload.kernel_id].memory_required_bytes,
            )
            memory_pressure = memory_need / max(1, resources.free_memory_bytes)
            latency_ratio = assessment.total_p95_ns / max(1.0, latency_scale)
            energy_ratio = assessment.estimated_energy_uj / max(1.0, energy_scale)
            locality_cost = 0.0 if assessment.node_id == workload.source_node_id else _TIER_COST[tier]
            evidence_cost = {
                ProfileEvidence.MEASURED: 0.0,
                ProfileEvidence.PROFILED: 0.25,
                ProfileEvidence.ASSUMED: 1.0,
            }[assessment.profile_evidence]
            w = self.weights
            score = (
                w.latency * latency_ratio
                + w.energy * energy_ratio
                + w.memory_pressure * memory_pressure
                + w.locality * locality_cost
                + w.evidence * evidence_cost
            )
            scored.append(replace(assessment, score=score))

        scored.sort(key=lambda item: (not item.feasible, item.score if item.score is not None else math.inf, item.node_id))
        selected = next(item for item in scored if item.feasible)
        if selected.profile_evidence is ProfileEvidence.MEASURED:
            status = PlacementStatus.PROPOSED_MEASURED
        elif selected.profile_evidence is ProfileEvidence.PROFILED:
            status = PlacementStatus.PROPOSED_PROFILED
        else:
            status = PlacementStatus.PROVISIONAL
        return PlacementDecision(
            workload_id=workload.workload_id,
            status=status,
            selected_node_id=selected.node_id,
            proposed_at_ns=now_ns,
            reason=(
                "lowest normalized policy-feasible placement score; proposal only, "
                "not a dispatch, authorization or execution receipt"
            ),
            candidates=tuple(scored),
        )
