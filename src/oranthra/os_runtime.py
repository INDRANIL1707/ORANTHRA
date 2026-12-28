"""ORANTHRA OS composition runtime.

This is the first application-level composition root for the spatial interaction
runtime. It wires the Sensorium/authority boundary, multimodal interaction
coordinator, spatial/optical service, KEI finite-graph validation, task
continuity, connectivity and compute-placement proposal. Platform drivers,
secure transports and provider side effects remain adapter responsibilities.
"""
from __future__ import annotations

from dataclasses import dataclass
import threading
from typing import Mapping, Sequence

from .coupling import Channel, Request, TaskCapsule, Plan, compile_interaction
from .intent_command_bridge import (
    CommandBuildResult,
    IntentCommandBridge,
)
from .intent_runtime import IntentEvidence
from .hypothesis_runtime import (
    HypothesisAdmission,
    IntentHypothesis,
    IntentHypothesisStore,
)
from .interaction_fabric import (
    EngineOutput,
    InteractionAssessment,
    InteractionProfile,
    MultimodalInteractionCoordinator,
)
from .kei.graph import GraphValidation, KernelGraph
from .os_layer import (
    AuthorityResult,
    CapabilityGrant,
    CommandRequest,
    ConfirmationReceipt,
    InputEvent,
    OranthraOSLayer,
    RegisteredProvider,
)
from .placement import (
    ComputePlacementBroker,
    ComputeWorkload,
    PlacementDecision,
    ProviderResources,
)
from .presentation_admission import (
    OpticalStateReport,
    PresentationDecision,
    PresentationPlan,
)
from .runtime import DurableJournal
from .spatial_runtime import (
    SpatialRuntime,
    SpatialSceneRegistration,
    SpatialTargetBinding,
)
from .spatial_sdk import LocalizationEstimate
from .system_fabric import SystemFabric, NodeDescriptor, LinkDescriptor
from .interlink import (
    PeerDirectory, PeerAdvertisement, PeerAttestation, CapabilityNegotiation,
    FederationStatus, InterLinkPlanner, PlaneRequirement, InterLinkBundleDecision,
)
from .handoff import (
    HandoffCoordinator, HandoffReadiness, SessionCommitProof,
    SessionContinuitySnapshot, SessionLease, HandoffTransaction,
)
from .interaction_activation import (
    ActivationDecision, ActivationEvidence, InteractionActivationGate,
    InteractionCandidate, OperationRiskPolicy, TargetEvidence,
)
from .compute_fabric import (
    ComputeFabricCoordinator, ComputeNodeProfile, ProviderExecutionReceipt,
    ModelResidency, ComputeStageContract, PuckTransport, PuckLinkBudget,
    PowerMode, PuckClockSyncEvidence, PuckLinkHealthSnapshot,
    PuckConnectionRecord, PuckLinkState,
)
from .buffer_fabric import (
    BufferAccessRequest, BufferTransferPlanner, ComputeBufferDescriptor,
    ComputeBufferRegistry,
)
from .rt_jepa_wsm.contracts import (
    ActionRecord as PredictiveActionRecord,
    CanonicalWorldUpdate,
    ObservationPacket as PredictiveObservationPacket,
    ObservedOutcome,
)
from .rt_jepa_wsm.runtime import RTJEPAWSMRuntime
from .rt_jepa_wsm.model_governance import (
    EvaluationEvidence, ModelArtifact, ModelGovernance, PromotionPolicy,
)


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _uint(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


@dataclass(frozen=True)
class TaskHandoff:
    """Portable task capsule only; no opaque process memory or sensor buffers."""

    task_id: str
    destination_provider_id: str
    exported_at_ns: int
    capsule: TaskCapsule

    def __post_init__(self) -> None:
        _text(self.task_id, "task_id")
        _text(self.destination_provider_id, "destination_provider_id")
        _uint(self.exported_at_ns, "exported_at_ns")
        if not isinstance(self.capsule, TaskCapsule) or self.capsule.task_id != self.task_id:
            raise ValueError("handoff capsule identity mismatch")


@dataclass(frozen=True)
class TaskEvent:
    task_id: str
    previous_version: int
    new_version: int
    evidence_ref: str
    event_time_ns: int
    event_type: str

    def __post_init__(self) -> None:
        for field in ("task_id", "evidence_ref", "event_type"):
            _text(getattr(self, field), field)
        for field in ("previous_version", "new_version", "event_time_ns"):
            _uint(getattr(self, field), field)
        if self.new_version != self.previous_version + 1:
            raise ValueError("task version must advance by exactly one")


class TaskContinuityStore:
    """In-memory optimistic-CAS store over portable Task Capsules.

    Durability is supplied by the OS journal/backend adapter. The store never
    contains raw biosignal buffers or opaque process memory.
    """

    def __init__(self, *, max_tasks: int = 100_000) -> None:
        _uint(max_tasks, "max_tasks")
        if max_tasks == 0:
            raise ValueError("max_tasks must be positive")
        self.max_tasks = max_tasks
        self._capsules: dict[str, TaskCapsule] = {}
        self._history: dict[str, list[TaskEvent]] = {}
        self._lock = threading.RLock()

    def create(self, capsule: TaskCapsule) -> TaskCapsule:
        if not isinstance(capsule, TaskCapsule):
            raise ValueError("capsule must be TaskCapsule")
        if capsule.progress == 1.0 and capsule.last_verified_result_ref is None:
            raise ValueError("completed task requires independently verified result evidence")
        with self._lock:
            if capsule.task_id in self._capsules:
                raise ValueError("task_id already exists")
            if len(self._capsules) >= self.max_tasks:
                raise OverflowError("task continuity store is full")
            self._capsules[capsule.task_id] = capsule
            self._history[capsule.task_id] = []
            return capsule

    def get(self, task_id: str) -> TaskCapsule:
        _text(task_id, "task_id")
        with self._lock:
            try:
                return self._capsules[task_id]
            except KeyError as exc:
                raise KeyError(f"unknown task_id: {task_id}") from exc

    def update(
        self,
        capsule: TaskCapsule,
        *,
        expected_version: int,
        evidence_ref: str,
        event_time_ns: int,
        event_type: str,
    ) -> TaskCapsule:
        if not isinstance(capsule, TaskCapsule):
            raise ValueError("capsule must be TaskCapsule")
        _uint(expected_version, "expected_version")
        _uint(event_time_ns, "event_time_ns")
        _text(evidence_ref, "evidence_ref")
        _text(event_type, "event_type")
        with self._lock:
            current = self.get(capsule.task_id)
            if current.state_version != expected_version:
                raise RuntimeError(
                    f"task version conflict: expected {expected_version}, current {current.state_version}"
                )
            if capsule.state_version != expected_version + 1:
                raise ValueError("replacement capsule must advance state_version by exactly one")
            if capsule.updated_at_ns < current.updated_at_ns:
                raise ValueError("task updated_at_ns cannot move backwards")
            if evidence_ref not in capsule.evidence_ids and evidence_ref != capsule.last_verified_result_ref:
                raise ValueError("update evidence must be referenced by the replacement capsule")
            if capsule.progress == 1.0 and capsule.last_verified_result_ref is None:
                raise ValueError("completed task requires independently verified result evidence")
            event = TaskEvent(
                task_id=capsule.task_id,
                previous_version=expected_version,
                new_version=capsule.state_version,
                evidence_ref=evidence_ref,
                event_time_ns=event_time_ns,
                event_type=event_type,
            )
            self._capsules[capsule.task_id] = capsule
            self._history[capsule.task_id].append(event)
            return capsule

    def history(self, task_id: str) -> tuple[TaskEvent, ...]:
        _text(task_id, "task_id")
        with self._lock:
            if task_id not in self._history:
                raise KeyError(task_id)
            return tuple(self._history[task_id])

    def export_handoff(
        self,
        task_id: str,
        *,
        destination_provider_id: str,
        now_ns: int,
    ) -> TaskHandoff:
        _text(destination_provider_id, "destination_provider_id")
        _uint(now_ns, "now_ns")
        capsule = self.get(task_id)
        return TaskHandoff(task_id, destination_provider_id, now_ns, capsule)


class ORANTHRAOSRuntime:
    """Cross-engine OS runtime; model outputs remain proposals until CFR/ODE gates."""

    def __init__(
        self,
        *,
        os_layer: OranthraOSLayer,
        interaction: MultimodalInteractionCoordinator | None = None,
        spatial: SpatialRuntime | None = None,
        fabric: SystemFabric | None = None,
        placement: ComputePlacementBroker | None = None,
        tasks: TaskContinuityStore | None = None,
        intent_bridge: IntentCommandBridge | None = None,
        intent_hypothesis_store: IntentHypothesisStore | None = None,
        journal: DurableJournal | None = None,
        predictive_runtime: RTJEPAWSMRuntime | None = None,
        streaming_wsm_service: object | None = None,
        model_governance: ModelGovernance | None = None,
        peer_directory: PeerDirectory | None = None,
        handoff_coordinator: HandoffCoordinator | None = None,
        interaction_activation_gate: InteractionActivationGate | None = None,
        interaction_risk_policy: OperationRiskPolicy | None = None,
        compute_fabric: ComputeFabricCoordinator | None = None,
        compute_buffer_registry: ComputeBufferRegistry | None = None,
    ) -> None:
        if not isinstance(os_layer, OranthraOSLayer):
            raise ValueError("os_layer must be OranthraOSLayer")
        self.os_layer = os_layer
        self.interaction = interaction or MultimodalInteractionCoordinator()
        self.spatial = spatial or SpatialRuntime()
        self.fabric = fabric or SystemFabric()
        self.placement = placement or ComputePlacementBroker()
        self.tasks = tasks or TaskContinuityStore()
        self.intent_bridge = intent_bridge
        self.intent_hypothesis_store = (
            intent_hypothesis_store or IntentHypothesisStore()
        )
        self.journal = journal
        self.predictive_runtime = predictive_runtime or RTJEPAWSMRuntime()
        self.streaming_wsm_service = streaming_wsm_service
        self.model_governance = model_governance
        self.peer_directory = peer_directory or PeerDirectory()
        self.handoff_coordinator = handoff_coordinator
        if interaction_activation_gate is not None and interaction_risk_policy is not None:
            raise ValueError("provide either a configured activation gate or an operation-risk policy, not both")
        self.interaction_activation_gate = interaction_activation_gate or InteractionActivationGate(
            risk_policy=interaction_risk_policy or OperationRiskPolicy({})
        )
        if compute_fabric is not None and compute_fabric.fabric is not self.fabric:
            raise ValueError("compute fabric coordinator must use this OS runtime's SystemFabric instance")
        self.compute_fabric = compute_fabric
        self.compute_buffer_registry = compute_buffer_registry
        if self.model_governance is not None and self.streaming_wsm_service is not None:
            self._validate_streaming_model_identity(self.streaming_wsm_service)

    def _record(self, event_type: str, payload: dict[str, object], *, now_ns: int) -> None:
        """Audit metadata only; never copy raw biometric payloads into the journal."""
        _text(event_type, "event_type")
        _uint(now_ns, "now_ns")
        if self.journal is not None:
            self.journal.append(event_type, payload, timestamp_ns=now_ns)

    # ---- Federated peer admission and multi-plane interlink ----

    def discover_federated_peer(self, advertisement: PeerAdvertisement, *, now_ns: int):
        record = self.peer_directory.discover(advertisement, now_ns=now_ns)
        self._record("OS_PEER_DISCOVERED", {
            "node_id": advertisement.node_id,
            "mechanism": advertisement.mechanism.value,
            "roles": sorted(x.value for x in advertisement.roles),
            "identity_admitted": False,
            "lifecycle": record.lifecycle.value,
        }, now_ns=now_ns)
        return record

    def admit_federated_peer(
        self,
        node: NodeDescriptor,
        attestation: PeerAttestation,
        negotiation: CapabilityNegotiation,
        *,
        now_ns: int,
    ):
        decision = self.peer_directory.admit(node, attestation, negotiation, now_ns=now_ns)
        if decision.status is FederationStatus.ADMITTED:
            if self.fabric.get_node(node.node_id) is None:
                self.fabric.register_node(node)
            else:
                self.fabric.replace_node(node)
        self._record("OS_PEER_ADMISSION_DECISION", {
            "node_id": node.node_id,
            "status": decision.status.value,
            "lifecycle": decision.peer.lifecycle.value if decision.peer else None,
            "identity_ref": decision.peer.identity_ref if decision.peer else None,
            "attestation_ref": decision.peer.attestation_ref if decision.peer else None,
            "negotiated_capabilities": [
                x.capability_id for x in decision.peer.negotiated_capabilities
            ] if decision.peer else [],
            "reason": decision.reason,
        }, now_ns=now_ns)
        return decision

    def register_federated_link(self, link: LinkDescriptor, *, now_ns: int) -> None:
        source = self.peer_directory.get(link.source_node_id)
        target = self.peer_directory.get(link.target_node_id)
        if source is None or target is None or source.lifecycle.value != "admitted" or target.lifecycle.value != "admitted":
            raise PermissionError("both link endpoints must be identity- and capability-admitted peers")
        if not self.fabric.node_is_eligible(link.source_node_id, now_ns=now_ns):
            raise PermissionError("source peer identity/heartbeat is not live")
        if not self.fabric.node_is_eligible(link.target_node_id, now_ns=now_ns):
            raise PermissionError("target peer identity/heartbeat is not live")
        self.fabric.register_link(link)
        self._record("OS_FEDERATED_LINK_REGISTERED", {
            "link_id": link.link_id,
            "source_node_id": link.source_node_id,
            "target_node_id": link.target_node_id,
            "planes": sorted(x.value for x in link.planes),
            "measured_at_ns": link.measured_at_ns,
            "measurement_ttl_ns": link.measurement_ttl_ns,
        }, now_ns=now_ns)

    def plan_interlink_bundle(
        self,
        source_node_id: str,
        target_node_id: str,
        requirements: Sequence[PlaneRequirement],
        *,
        now_ns: int,
    ) -> InterLinkBundleDecision:
        for node_id in (source_node_id, target_node_id):
            peer = self.peer_directory.get(node_id)
            if peer is None or peer.lifecycle.value != "admitted":
                raise PermissionError(f"peer is not admitted: {node_id}")
        decision = InterLinkPlanner(self.fabric).plan(
            source_node_id, target_node_id, requirements, now_ns=now_ns,
        )
        self._record("OS_INTERLINK_BUNDLE_PLANNED", {
            "source_node_id": source_node_id,
            "target_node_id": target_node_id,
            "status": decision.status.value,
            "routes": {
                plane.value: {
                    "link_path": list(route.link_path),
                    "node_path": list(route.node_path),
                    "latency_p95_ns": route.latency_p95_ns,
                    "payload_bytes": route.payload_bytes,
                } for plane, route in (decision.bundle.routes.items() if decision.bundle else [])
            },
            "missing_optional_planes": [
                x.value for x in (decision.bundle.missing_optional_planes if decision.bundle else ())
            ],
            "reason": decision.reason,
        }, now_ns=now_ns)
        return decision

    # ---- Session continuity and cross-device transition ----

    def _require_handoff_coordinator(self) -> HandoffCoordinator:
        if self.handoff_coordinator is None:
            raise RuntimeError("trusted HandoffCoordinator is not configured")
        return self.handoff_coordinator

    def register_session_lease(self, lease: SessionLease, *, now_ns: int) -> None:
        coordinator = self._require_handoff_coordinator()
        peer = self.peer_directory.get(lease.owner_node_id)
        if peer is None or peer.lifecycle.value != "admitted":
            raise PermissionError("initial session owner must be an admitted peer")
        if not self.fabric.node_is_eligible(lease.owner_node_id, now_ns=now_ns):
            raise PermissionError("initial session owner is not live in the system fabric")
        if now_ns >= lease.valid_until_ns:
            raise ValueError("session lease has already expired")
        coordinator.register_session(lease)
        self._record("OS_SESSION_LEASE_REGISTERED", {
            "session_id": lease.session_id,
            "owner_node_id": lease.owner_node_id,
            "epoch": lease.epoch,
            "lease_ref": lease.lease_ref,
            "valid_until_ns": lease.valid_until_ns,
        }, now_ns=now_ns)

    def prepare_session_handoff(
        self,
        handoff_id: str,
        snapshot: SessionContinuitySnapshot,
        destination_node_id: str,
        *,
        expected_epoch: int,
        now_ns: int,
    ) -> HandoffTransaction:
        coordinator = self._require_handoff_coordinator()
        destination = self.peer_directory.get(destination_node_id)
        source = self.peer_directory.get(snapshot.source_node_id)
        if source is None or source.lifecycle.value != "admitted":
            raise PermissionError("handoff source must remain an admitted peer during preparation")
        if not self.fabric.node_is_eligible(snapshot.source_node_id, now_ns=now_ns):
            raise PermissionError("handoff source is no longer live in the system fabric")
        if destination is None or destination.lifecycle.value != "admitted":
            raise PermissionError("handoff destination must be an admitted peer")
        if not self.fabric.node_is_eligible(destination_node_id, now_ns=now_ns):
            raise PermissionError("handoff destination is not live in the system fabric")
        transaction = coordinator.prepare(
            handoff_id, snapshot, destination_node_id,
            expected_epoch=expected_epoch, now_ns=now_ns,
        )
        self._record("OS_HANDOFF_PREPARED", {
            "handoff_id": handoff_id,
            "session_id": snapshot.session_id,
            "source_node_id": snapshot.source_node_id,
            "destination_node_id": destination_node_id,
            "source_epoch": snapshot.source_epoch,
            "snapshot_sha256": snapshot.snapshot_digest,
            "task_count": len(snapshot.task_capsules),
            "surface_count": len(snapshot.surfaces),
            "raw_sensor_payload_transferred": False,
        }, now_ns=now_ns)
        return transaction

    def mark_handoff_destination_ready(
        self,
        handoff_id: str,
        readiness: HandoffReadiness,
        *,
        now_ns: int,
        allow_2d_reflow: bool = True,
    ) -> HandoffTransaction:
        peer = self.peer_directory.get(readiness.destination_node_id)
        if peer is None or peer.lifecycle.value != "admitted":
            raise PermissionError("destination peer lost federation admission")
        if not self.fabric.node_is_eligible(readiness.destination_node_id, now_ns=now_ns):
            raise PermissionError("destination peer is not currently live")
        transaction = self._require_handoff_coordinator().mark_destination_ready(
            handoff_id, readiness, now_ns=now_ns, allow_2d_reflow=allow_2d_reflow,
        )
        self._record("OS_HANDOFF_DESTINATION_READY", {
            "handoff_id": handoff_id,
            "destination_node_id": readiness.destination_node_id,
            "snapshot_sha256": readiness.snapshot_digest,
            "surface_transitions": [
                {"surface_id": x.surface_id, "strategy": x.strategy.value,
                 "preserve_focus": x.preserve_focus, "reason": x.reason}
                for x in transaction.transition_plan.surfaces
            ],
            "crossfade_duration_ms": transaction.transition_plan.crossfade_duration_ms,
            "input_epoch_after": transaction.transition_plan.input_epoch_after,
        }, now_ns=now_ns)
        return transaction

    def mark_handoff_commit_pending(self, handoff_id: str, *, now_ns: int):
        transaction = self._require_handoff_coordinator().mark_commit_pending(
            handoff_id, now_ns=now_ns,
        )
        self._record("OS_HANDOFF_COMMIT_PENDING", {
            "handoff_id": handoff_id,
            "source_retains_authority_until_commit_receipt": True,
        }, now_ns=now_ns)
        return transaction

    def commit_session_handoff(
        self,
        handoff_id: str,
        proof: SessionCommitProof,
    ) -> SessionLease:
        lease = self._require_handoff_coordinator().commit(handoff_id, proof)
        self._record("OS_HANDOFF_COMMITTED", {
            "handoff_id": handoff_id,
            "session_id": lease.session_id,
            "new_owner_node_id": lease.owner_node_id,
            "new_epoch": lease.epoch,
            "lease_ref": lease.lease_ref,
            "commit_proof_ref": proof.authority_ref,
            "old_epoch_fenced": True,
        }, now_ns=proof.committed_at_ns)
        return lease

    def reconcile_session_handoff(
        self,
        handoff_id: str,
        *,
        verified_outcome_refs: Sequence[str],
        unresolved_operation_refs: Sequence[str],
        now_ns: int,
    ):
        transaction = self._require_handoff_coordinator().reconcile(
            handoff_id, verified_outcome_refs=verified_outcome_refs,
            unresolved_operation_refs=unresolved_operation_refs, now_ns=now_ns,
        )
        self._record("OS_HANDOFF_RECONCILED", {
            "handoff_id": handoff_id,
            "phase": transaction.phase.value,
            "unresolved_operation_refs": list(unresolved_operation_refs),
            "reason": transaction.reason,
        }, now_ns=now_ns)
        return transaction

    def abort_session_handoff(self, handoff_id: str, *, reason: str, now_ns: int):
        transaction = self._require_handoff_coordinator().abort(handoff_id, reason=reason)
        self._record("OS_HANDOFF_ABORTED", {
            "handoff_id": handoff_id,
            "source_owner_unchanged": True,
            "reason": reason,
        }, now_ns=now_ns)
        return transaction

    # ---- Model-aware compute fabric and main compute puck ----

    def _require_compute_fabric(self) -> ComputeFabricCoordinator:
        if self.compute_fabric is None:
            raise RuntimeError("model-aware compute fabric coordinator is not attached")
        return self.compute_fabric

    def attach_compute_fabric(self, coordinator: ComputeFabricCoordinator) -> None:
        if not isinstance(coordinator, ComputeFabricCoordinator):
            raise ValueError("coordinator must be ComputeFabricCoordinator")
        if coordinator.fabric is not self.fabric:
            raise ValueError("compute coordinator and OS runtime must share one SystemFabric")
        if self.compute_fabric is not None and self.compute_fabric is not coordinator:
            raise RuntimeError("a compute fabric coordinator is already attached")
        self.compute_fabric = coordinator

    def register_compute_endpoint(
        self,
        profile: ComputeNodeProfile,
        resources: ProviderResources,
        *,
        now_ns: int,
    ) -> None:
        peer = self.peer_directory.get(profile.node_id)
        if peer is None or peer.lifecycle.value != "admitted":
            raise PermissionError("compute endpoint must be an identity-admitted federation peer")
        if not self.fabric.node_is_eligible(profile.node_id, now_ns=now_ns):
            raise PermissionError("compute endpoint identity/heartbeat is not live")
        self._require_compute_fabric().register_endpoint(profile, resources)
        self._record("OS_COMPUTE_ENDPOINT_REGISTERED", {
            "node_id": profile.node_id,
            "role": profile.role.value,
            "profile_id": profile.profile_id,
            "configuration_epoch": profile.configuration_epoch,
            "accelerators": [
                {"engine_id": x.engine_id, "kind": x.kind.value,
                 "architecture": x.architecture,
                 "kernel_ids": sorted(x.supported_kernel_ids)}
                for x in profile.accelerators
            ],
            "memory_pools": [
                {"pool_id": x.pool_id, "domain": x.domain.value,
                 "capacity_bytes": x.capacity_bytes,
                 "privacy_ceiling": x.privacy_ceiling.value,
                 "secure": x.secure}
                for x in profile.memory_pools
            ],
        }, now_ns=now_ns)

    def update_compute_endpoint(
        self,
        profile: ComputeNodeProfile,
        resources: ProviderResources,
        *,
        now_ns: int,
    ) -> None:
        peer = self.peer_directory.get(profile.node_id)
        if peer is None or peer.lifecycle.value != "admitted" or not self.fabric.node_is_eligible(profile.node_id, now_ns=now_ns):
            raise PermissionError("compute endpoint is not currently admitted and live")
        self._require_compute_fabric().update_endpoint(profile, resources)
        self._record("OS_COMPUTE_ENDPOINT_PROFILE_UPDATED", {
            "node_id": profile.node_id,
            "configuration_epoch": profile.configuration_epoch,
            "profile_id": profile.profile_id,
        }, now_ns=now_ns)

    def register_resident_model(self, residency: ModelResidency, *, now_ns: int) -> None:
        peer = self.peer_directory.get(residency.node_id)
        if peer is None or peer.lifecycle.value != "admitted":
            raise PermissionError("model residency must belong to an admitted compute peer")
        if not self.fabric.node_is_eligible(residency.node_id, now_ns=now_ns):
            raise PermissionError("model residency endpoint identity/heartbeat is not live")
        self._require_compute_fabric().register_model_residency(residency)
        self._record("OS_MODEL_RESIDENCY_REGISTERED", {
            "node_id": residency.node_id,
            "model_id": residency.model_id,
            "model_version": residency.model_version,
            "checkpoint_sha256": residency.checkpoint_sha256,
            "engine_ids": sorted(residency.engine_ids),
            "memory_bytes": residency.memory_bytes,
            "privacy_class": residency.privacy_class.value,
            "state": residency.state.value,
            "runtime_id": residency.runtime_id,
            "valid_until_ns": residency.valid_until_ns,
        }, now_ns=now_ns)

    def _require_compute_buffer_registry(self) -> ComputeBufferRegistry:
        if self.compute_buffer_registry is None:
            raise RuntimeError("trusted ComputeBufferRegistry/descriptor verifier is not configured")
        return self.compute_buffer_registry

    def attach_compute_buffer_registry(self, registry: ComputeBufferRegistry) -> None:
        if not isinstance(registry, ComputeBufferRegistry):
            raise ValueError("registry must be ComputeBufferRegistry")
        if self.compute_buffer_registry is not None and self.compute_buffer_registry is not registry:
            raise RuntimeError("a compute buffer registry is already attached")
        self.compute_buffer_registry = registry

    def observe_main_puck_link_health(
        self,
        snapshot: PuckLinkHealthSnapshot,
        *,
        now_ns: int,
    ) -> PuckConnectionRecord:
        record = self._require_compute_fabric().observe_puck_health(snapshot, now_ns=now_ns)
        self._record("OS_MAIN_PUCK_LINK_HEALTH", {
            "binding_id": snapshot.binding_id,
            "state": record.state.value,
            "healthy_consecutive_samples": record.healthy_consecutive_samples,
            "source_measurement_ref": snapshot.source_measurement_ref,
            "plane_health": {
                plane.value: {
                    "forward_p95_ns": health.forward_latency_p95_ns,
                    "reverse_p95_ns": health.reverse_latency_p95_ns,
                    "bandwidth_bytes_per_s": health.bandwidth_bytes_per_s,
                    "loss_ppm": health.loss_ppm,
                    "event_time_uncertainty_ns": health.event_time_uncertainty_ns,
                    "sample_count": health.sample_count,
                } for plane, health in snapshot.planes.items()
            },
            "reason": record.reason,
        }, now_ns=now_ns)
        return record

    def main_puck_connection(self, binding_id: str) -> PuckConnectionRecord:
        return self._require_compute_fabric().puck_connection(binding_id)

    def revoke_main_puck_binding(
        self,
        binding_id: str,
        *,
        now_ns: int,
        reason: str,
    ) -> PuckConnectionRecord:
        record = self._require_compute_fabric().revoke_puck_binding(
            binding_id, now_ns=now_ns, reason=reason,
        )
        self._record("OS_MAIN_PUCK_LINK_REVOKED", {
            "binding_id": binding_id,
            "state": record.state.value,
            "reason": reason,
        }, now_ns=now_ns)
        return record

    def register_compute_buffer(self, descriptor: ComputeBufferDescriptor, *, now_ns: int) -> None:
        peer = self.peer_directory.get(descriptor.producer_node_id)
        if peer is None or peer.lifecycle.value != "admitted":
            raise PermissionError("buffer producer must be an admitted federation peer")
        if not self.fabric.node_is_eligible(descriptor.producer_node_id, now_ns=now_ns):
            raise PermissionError("buffer producer identity/heartbeat is not live")
        self._require_compute_buffer_registry().register(descriptor)
        self._record("OS_COMPUTE_BUFFER_REGISTERED", {
            "buffer_id": descriptor.buffer_id,
            "producer_node_id": descriptor.producer_node_id,
            "schema_id": descriptor.schema_id,
            "format_id": descriptor.format_id,
            "shape": list(descriptor.shape),
            "size_bytes": descriptor.size_bytes,
            "data_class": descriptor.data_class.value,
            "privacy_class": descriptor.privacy_class.value,
            "memory_domain": descriptor.memory_domain.value,
            "memory_pool_id": descriptor.memory_pool_id,
            "secure": descriptor.secure,
            "content_sha256": descriptor.content_sha256,
            "valid_until_ns": descriptor.valid_until_ns,
        }, now_ns=now_ns)

    def revoke_compute_buffer(self, buffer_id: str, *, now_ns: int) -> None:
        self._require_compute_buffer_registry().revoke(buffer_id)
        self._record("OS_COMPUTE_BUFFER_REVOKED", {
            "buffer_id": buffer_id,
            "transfer_admission_revoked": True,
        }, now_ns=now_ns)

    def plan_compute_buffer_transfer(
        self,
        request: BufferAccessRequest,
        *,
        now_ns: int,
    ):
        coordinator = self._require_compute_fabric()
        registry = self._require_compute_buffer_registry()
        for node_id in (registry.get(request.buffer_id).producer_node_id,
                        request.destination_node_id):
            peer = self.peer_directory.get(node_id)
            if peer is None or peer.lifecycle.value != "admitted":
                raise PermissionError(f"buffer transfer endpoint is not admitted: {node_id}")
        planner = BufferTransferPlanner(
            fabric=self.fabric,
            profiles=coordinator.endpoint_profiles(),
            registry=registry,
        )
        plan = planner.plan(request, now_ns=now_ns)
        self._record("OS_COMPUTE_BUFFER_TRANSFER_PLANNED", {
            "request_id": plan.request_id,
            "buffer_id": plan.buffer_id,
            "source_node_id": plan.source_node_id,
            "destination_node_id": plan.destination_node_id,
            "mode": plan.mode.value,
            "transfer_bytes": plan.transfer_bytes,
            "destination_memory_pool_id": plan.destination_memory_pool_id,
            "route_link_path": list(plan.route.link_path) if plan.route else [],
            "route_p95_ns": plan.route.latency_p95_ns if plan.route else None,
            "privacy_class": plan.privacy_class.value,
            "reason": plan.reason,
            "transfer_executed": False,
        }, now_ns=now_ns)
        return plan

    def plan_compute_stage(self, stage: ComputeStageContract, *, now_ns: int):
        decision = self._require_compute_fabric().plan_stage(stage, now_ns=now_ns)
        self._record("OS_COMPUTE_STAGE_PLANNED", {
            "stage_id": stage.stage_id,
            "workload_id": stage.workload.workload_id,
            "placement_status": decision.decision.placement.status.value,
            "selected_node_id": decision.decision.placement.selected_node_id,
            "selected_engine_id": decision.decision.selected_engine_id,
            "selected_memory_pool_id": decision.decision.selected_memory_pool_id,
            "model_sha256": stage.required_model_sha256,
            "proposal_only": True,
            "reason": decision.decision.reason,
        }, now_ns=now_ns)
        return decision

    def reserve_compute_stage(
        self,
        stage_id: str,
        *,
        reservation_id: str,
        now_ns: int,
        lease_duration_ns: int,
    ):
        reservation = self._require_compute_fabric().reserve(
            stage_id, reservation_id=reservation_id,
            now_ns=now_ns, lease_duration_ns=lease_duration_ns,
        )
        self._record("OS_COMPUTE_RESOURCE_RESERVED", {
            "reservation_id": reservation.reservation_id,
            "stage_id": reservation.stage_id,
            "workload_id": reservation.workload_id,
            "node_id": reservation.node_id,
            "engine_id": reservation.engine_id,
            "memory_pool_id": reservation.memory_pool_id,
            "memory_bytes": reservation.memory_bytes,
            "model_sha256": reservation.model_sha256,
            "configuration_epoch": reservation.configuration_epoch,
            "lease_epoch": reservation.lease_epoch,
            "expires_at_ns": reservation.expires_at_ns,
            "execution_state": reservation.state.value,
        }, now_ns=now_ns)
        return reservation

    def accept_compute_execution_receipt(
        self,
        receipt: ProviderExecutionReceipt,
        *,
        now_ns: int,
    ):
        state = self._require_compute_fabric().accept_provider_receipt(receipt, now_ns=now_ns)
        self._record("OS_COMPUTE_PROVIDER_RECEIPT", {
            "receipt_id": receipt.receipt_id,
            "reservation_id": receipt.reservation_id,
            "workload_id": receipt.workload_id,
            "node_id": receipt.node_id,
            "execution_id": receipt.execution_id,
            "engine_id": receipt.engine_id,
            "receipt_kind": receipt.kind.value,
            "execution_state": state.value,
            "output_buffer_refs": list(receipt.output_buffer_refs),
            "result_sha256": receipt.result_sha256,
            "provider_identity_ref": receipt.provider_identity_ref,
            "verifier_ref": receipt.verifier_ref,
        }, now_ns=now_ns)
        return state

    def request_compute_cancellation(self, reservation_id: str, *, now_ns: int):
        reservation = self._require_compute_fabric().request_cancel(reservation_id)
        self._record("OS_COMPUTE_CANCELLATION_REQUESTED", {
            "reservation_id": reservation_id,
            "node_id": reservation.node_id,
            "execution_state": reservation.state.value,
            "provider_receipt_required": True,
        }, now_ns=now_ns)
        return reservation

    def bind_main_compute_puck(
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
    ):
        for node_id in (puck_node_id, peripheral_node_id):
            peer = self.peer_directory.get(node_id)
            if peer is None or peer.lifecycle.value != "admitted":
                raise PermissionError(f"puck/peripheral endpoint is not admitted: {node_id}")
        if not self.fabric.node_is_eligible(puck_node_id, now_ns=now_ns) or not self.fabric.node_is_eligible(peripheral_node_id, now_ns=now_ns):
            raise PermissionError("puck/peripheral endpoint heartbeat or identity is stale")
        binding = self._require_compute_fabric().bind_puck_peripheral(
            binding_id, puck_node_id, peripheral_node_id,
            plane_transports=plane_transports, budget=budget, power_mode=power_mode,
            clock_sync=clock_sync, now_ns=now_ns,
        )
        self._record("OS_MAIN_COMPUTE_PUCK_BOUND", {
            "binding_id": binding.binding_id,
            "puck_node_id": binding.puck_node_id,
            "peripheral_node_id": binding.peripheral_node_id,
            "peripheral_role": binding.peripheral_role.value,
            "plane_transports": {plane.value: transport.value for plane, transport in binding.plane_transports.items()},
            "power_mode": binding.power_mode.value,
            "event_time_uncertainty_ns": binding.event_time_uncertainty_ns,
            "configuration_epoch": binding.configuration_epoch,
            "plane_routes": {
                plane.value: {
                    "forward": list(pair.first_to_second.link_path),
                    "reverse": list(pair.second_to_first.link_path),
                    "forward_p95_ns": pair.first_to_second.latency_p95_ns,
                    "reverse_p95_ns": pair.second_to_first.latency_p95_ns,
                } for plane, pair in binding.routes.items()
            },
        }, now_ns=now_ns)
        return binding

    # ---- Intent activation is a proposal gate, never an authority grant ----

    def evaluate_interaction_activation(
        self,
        candidate: InteractionCandidate,
        activations: Sequence[ActivationEvidence],
        *,
        now_ns: int,
        target: TargetEvidence | None = None,
    ) -> ActivationDecision:
        decision = self.interaction_activation_gate.evaluate(
            candidate, activations, now_ns=now_ns, target=target,
        )
        self._record("OS_INTERACTION_ACTIVATION_ASSESSED", {
            "candidate_id": candidate.candidate_id,
            "intent_id": candidate.intent_id,
            "status": decision.status.value,
            "accepted_activation_ids": list(decision.accepted_activation_ids),
            "requires_cfr_confirmation": decision.requires_cfr_confirmation,
            "authority_granted": False,
            "reason": decision.reason,
        }, now_ns=now_ns)
        return decision

    def receive_input(self, event: InputEvent, *, now_ns: int):
        if not isinstance(event, InputEvent):
            raise ValueError("event must be InputEvent")
        result = self.os_layer.receive(event, now_ns=now_ns)
        self._record(
            "OS_INPUT_INGRESS",
            {
                "event_id": event.event_id,
                "source_id": event.source_id,
                "sequence": event.sequence,
                "channel": event.channel.value,
                "privacy": event.privacy.value,
                "payload_sha256": event.fingerprint,
                "ingress_status": result.status.value,
                "queue_depth": result.queue_depth,
            },
            now_ns=now_ns,
        )
        return result

    def drain_inputs(self, *, max_items: int = 64) -> tuple[InputEvent, ...]:
        return self.os_layer.next_events(max_items=max_items)

    def submit_intent_hypothesis(
        self,
        hypothesis: IntentHypothesis | Mapping[str, object],
        *,
        now_ns: int,
    ) -> HypothesisAdmission:
        """Store a semantic proposal for UI/context; this is not IntentEvidence.

        The inbox is intentionally separate from MultimodalInteractionCoordinator,
        IntentArbiter and IntentCommandBridge. A stored hypothesis never fills a
        command, target or activation role and cannot trigger a command request.
        """
        _uint(now_ns, "now_ns")
        if isinstance(hypothesis, Mapping):
            hypothesis = IntentHypothesis.from_dict(hypothesis)
        if not isinstance(hypothesis, IntentHypothesis):
            raise ValueError("hypothesis must be an IntentHypothesis or v1 mapping")
        admission = self.intent_hypothesis_store.submit(
            hypothesis, now_ns=now_ns
        )
        self._record(
            "OS_INTENT_HYPOTHESIS_INBOX",
            {
                "intent_id": hypothesis.intent_id,
                "candidate_id": hypothesis.candidate_id,
                "parent_intent_id": hypothesis.parent_intent_id,
                "producer_layer": hypothesis.producer_layer,
                "producer_component_id": hypothesis.producer_component_id,
                "producer_version": hypothesis.producer_version,
                "run_id": hypothesis.run_id,
                "risk": hypothesis.risk.value,
                "status": hypothesis.status.value,
                "admission": admission.status.value,
                "reason": admission.reason,
                "evidence_refs": list(hypothesis.evidence_refs),
                "reason_codes": list(hypothesis.reason_codes),
                "authority_requested": False,
                "execution_started": False,
            },
            now_ns=now_ns,
        )
        return admission

    def active_intent_hypotheses(
        self,
        candidate_id: str,
        *,
        now_ns: int,
    ) -> tuple[IntentHypothesis, ...]:
        """Return active semantic proposals for presentation/clarification only."""
        return self.intent_hypothesis_store.active_for_candidate(
            candidate_id, now_ns=now_ns
        )

    def submit_engine_output(self, output: EngineOutput, *, now_ns: int) -> bool:
        _uint(now_ns, "now_ns")
        inserted = self.interaction.submit(output)
        self._record(
            "OS_ENGINE_OUTPUT",
            {
                "evidence_id": output.evidence_id,
                "event_id": output.event_id,
                "candidate_id": output.candidate_id,
                "source_id": output.source_id,
                "engine_family": output.family.value,
                "role": output.role.value,
                "acquisition_state": output.quality.state.value,
                "quality_profile": output.quality.profile_id,
                "calibration_ref": output.quality.calibration_ref,
                "semantic_confidence": float(output.confidence),
                "model_version": output.model_version,
                "inserted": inserted,
            },
            now_ns=now_ns,
        )
        return inserted

    def assess_interaction(
        self,
        candidate_id: str,
        profile: InteractionProfile,
        *,
        now_ns: int,
    ) -> InteractionAssessment:
        result = self.interaction.assess(candidate_id, profile, now_ns=now_ns)
        self._record(
            "OS_INTERACTION_ASSESSMENT",
            {
                "candidate_id": candidate_id,
                "profile_id": profile.profile_id,
                "status": result.assessment.status.value,
                "action": result.assessment.action,
                "target_id": result.assessment.target_id,
                "evidence_ids": list(result.assessment.supporting_evidence_ids),
                "event_ids": list(result.assessment.supporting_event_ids),
                "reason_codes": list(result.assessment.reasons),
                "authority_requested": False,
                "execution_started": False,
            },
            now_ns=now_ns,
        )
        return result

    def compile_interaction(
        self,
        request: Request,
        channels: Sequence[Channel],
        *,
        now_ns: int,
    ) -> Plan:
        plan = compile_interaction(request, channels)
        self._record(
            "OS_INTERACTION_PLAN",
            {
                "task_id": plan.task_id,
                "action": plan.action.value,
                "channel_id": plan.channel_id,
                "reason": plan.reason,
                "compiler_version": plan.compiler_version,
            },
            now_ns=now_ns,
        )
        return plan

    def register_scene(self, registration: SpatialSceneRegistration, *, now_ns: int) -> None:
        self.spatial.register_scene(registration)
        self._record(
            "OS_SPATIAL_SCENE_REGISTERED",
            {
                "registration_id": registration.registration_id,
                "scene_id": registration.scene.scene_id,
                "world_frame_id": registration.world_frame_id,
                "calibration_ref": registration.calibration_ref,
            },
            now_ns=now_ns,
        )

    def update_localization(self, pose: LocalizationEstimate, *, now_ns: int) -> None:
        self.spatial.update_localization(pose)
        self._record(
            "OS_LOCALIZATION_UPDATE",
            {
                "provider_id": pose.provider_id,
                "event_time_ns": pose.timestamp_ns,
                "timestamp_uncertainty_ns": pose.timestamp_uncertainty_ns,
                "world_frame": pose.world_frame,
                "tracking_state": pose.tracking_state.value,
                "scale_status": pose.scale_status.value,
                "calibration_epoch": pose.calibration_epoch,
                "source_event_ids": list(pose.source_event_ids),
            },
            now_ns=now_ns,
        )

    def bind_spatial_target(self, **kwargs) -> SpatialTargetBinding:
        result = self.spatial.bind_target(**kwargs)
        self._record(
            "OS_SPATIAL_TARGET_BOUND",
            {
                "target_id": result.target_id,
                "scene_id": result.scene_id,
                "scene_path": result.scene_path,
                "world_frame_id": result.world_frame_id,
                "calibration_refs": list(result.calibration_refs),
                "source_event_ids": list(result.source_event_ids),
                "translation_error_upper_bound_m": result.translation_error_upper_bound_m,
            },
            now_ns=kwargs["now_ns"],
        )
        return result

    def admit_presentation(
        self,
        plan: PresentationPlan,
        optical_state: OpticalStateReport,
        *,
        now_ns: int,
    ) -> PresentationDecision:
        decision = self.spatial.admit_presentation(plan, optical_state, now_ns=now_ns)
        self._record(
            "OS_PRESENTATION_ADMISSION",
            {
                "plan_id": plan.plan_id,
                "intent_id": plan.intent_id,
                "optical_report_id": optical_state.report_id,
                "status": decision.status.value,
                "reason_codes": list(decision.reason_codes),
                "fallback": decision.fallback.value if decision.fallback else None,
            },
            now_ns=now_ns,
        )
        return decision

    def validate_kernel_graph(self, graph: KernelGraph, *, now_ns: int) -> GraphValidation:
        if not isinstance(graph, KernelGraph):
            raise ValueError("graph must be KernelGraph")
        result = graph.validate()
        self._record(
            "OS_KEI_GRAPH_VALIDATION",
            {
                "graph_id": graph.graph_id,
                "graph_version": graph.graph_version,
                "intent_id": graph.intent_id,
                "task_id": graph.task_id,
                "valid": result.valid,
                "topological_order": list(result.topological_order),
                "errors": list(result.errors),
                "warnings": list(result.warnings),
            },
            now_ns=now_ns,
        )
        return result

    def propose_compute_placement(
        self,
        workload: ComputeWorkload,
        providers: Sequence[ProviderResources],
        *,
        now_ns: int,
    ) -> PlacementDecision:
        result = self.placement.plan(workload, providers, fabric=self.fabric, now_ns=now_ns)
        self._record(
            "OS_COMPUTE_PLACEMENT_PROPOSAL",
            {
                "workload_id": result.workload_id,
                "status": result.status.value,
                "selected_node_id": result.selected_node_id,
                "reason": result.reason,
                "candidate_count": len(result.candidates),
            },
            now_ns=now_ns,
        )
        return result

    def create_task(self, capsule: TaskCapsule, *, now_ns: int) -> TaskCapsule:
        result = self.tasks.create(capsule)
        self._record(
            "OS_TASK_CREATED",
            {
                "task_id": result.task_id,
                "state_version": result.state_version,
                "goal": result.goal,
                "required_capabilities": list(result.required_capabilities),
            },
            now_ns=now_ns,
        )
        return result

    def update_task(
        self,
        capsule: TaskCapsule,
        *,
        expected_version: int,
        evidence_ref: str,
        event_time_ns: int,
    ) -> TaskCapsule:
        result = self.tasks.update(
            capsule,
            expected_version=expected_version,
            evidence_ref=evidence_ref,
            event_time_ns=event_time_ns,
            event_type="TASK_STATE_UPDATED",
        )
        self._record(
            "OS_TASK_UPDATED",
            {
                "task_id": result.task_id,
                "previous_state_version": expected_version,
                "state_version": result.state_version,
                "evidence_ref": evidence_ref,
                "progress": result.progress,
                "last_verified_result_ref": result.last_verified_result_ref,
            },
            now_ns=event_time_ns,
        )
        return result

    def export_task_handoff(
        self,
        task_id: str,
        *,
        destination_provider_id: str,
        now_ns: int,
    ) -> TaskHandoff:
        handoff = self.tasks.export_handoff(
            task_id,
            destination_provider_id=destination_provider_id,
            now_ns=now_ns,
        )
        self._record(
            "OS_TASK_HANDOFF_EXPORTED",
            {
                "task_id": task_id,
                "state_version": handoff.capsule.state_version,
                "destination_provider_id": destination_provider_id,
                "evidence_ids": list(handoff.capsule.evidence_ids),
                "required_capabilities": list(handoff.capsule.required_capabilities),
            },
            now_ns=now_ns,
        )
        return handoff

    def prepare_command(
        self,
        *,
        candidate_id: str,
        profile: InteractionProfile,
        principal_id: str,
        target_device_id: str,
        request_id: str,
        idempotency_key: str,
        parameters: dict[str, object],
        now_ns: int,
        request_ttl_ns: int,
        local_only: bool,
    ) -> CommandBuildResult:
        """Build a fresh-evidence request candidate; does not authorize or execute."""
        if self.intent_bridge is None:
            raise RuntimeError("IntentCommandBridge is not configured")
        assessment = self.interaction.assess(candidate_id, profile, now_ns=now_ns)
        evidence = tuple(x.to_intent_evidence() for x in self.interaction.get_candidate(candidate_id))
        return self.intent_bridge.prepare(
            assessment.assessment,
            evidence,
            evidence_policy=profile.policy,
            principal_id=principal_id,
            target_device_id=target_device_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            parameters=parameters,
            now_ns=now_ns,
            request_ttl_ns=request_ttl_ns,
            local_only=local_only,
        )

    def attach_streaming_wsm_service(self, service: object) -> None:
        """Attach an optional Torch backend without making it an OS dependency."""
        required = ("create_session", "submit_observation", "submit_action", "advance")
        if any(not callable(getattr(service, name, None)) for name in required):
            raise ValueError("streaming WSM service does not satisfy the runtime adapter contract")
        self._validate_streaming_model_identity(service)
        self.streaming_wsm_service = service

    def _validate_streaming_model_identity(self, service: object) -> None:
        if self.model_governance is None:
            return
        active = self.model_governance.active.artifact
        if (getattr(service, "model_id", None) != active.model_id
                or getattr(service, "model_version", None) != active.model_version):
            raise RuntimeError("streaming backend does not match the currently promoted model artifact")

    def _require_streaming_wsm(self):
        if self.streaming_wsm_service is None:
            raise RuntimeError("no streaming RT-JEPA–WSM backend is attached")
        return self.streaming_wsm_service

    def register_model_candidate(self, candidate_id: str, artifact: ModelArtifact) -> None:
        if self.model_governance is None:
            raise RuntimeError("model governance is not configured")
        self.model_governance.register_candidate(candidate_id, artifact)
        self._record("OS_MODEL_CANDIDATE_REGISTERED", {
            "candidate_id": candidate_id, "model_id": artifact.model_id,
            "model_version": artifact.model_version,
            "checkpoint_sha256": artifact.checkpoint_sha256,
        }, now_ns=artifact.trained_at_ns)

    def attach_model_evaluation(self, candidate_id: str, evidence: EvaluationEvidence) -> None:
        if self.model_governance is None:
            raise RuntimeError("model governance is not configured")
        self.model_governance.attach_evaluation(candidate_id, evidence)
        self._record("OS_MODEL_SHADOW_EVALUATION_ATTACHED", {
            "candidate_id": candidate_id, "evaluation_id": evidence.evaluation_id,
            "candidate_sha256": evidence.candidate_sha256,
            "baseline_sha256": evidence.baseline_sha256,
            "evidence_level": evidence.evidence_level.value,
            "split_manifest_sha256": evidence.split_manifest_sha256,
            "sample_count": evidence.sample_count,
        }, now_ns=evidence.completed_at_ns)

    def promote_model_candidate(
        self, candidate_id: str, *, policy: PromotionPolicy,
        reviewer_acceptance_ref: str, now_ns: int,
    ):
        if self.model_governance is None:
            raise RuntimeError("model governance is not configured")
        promoted = self.model_governance.promote(
            candidate_id, policy=policy,
            reviewer_acceptance_ref=reviewer_acceptance_ref, now_ns=now_ns,
        )
        self._record("OS_MODEL_PROMOTED", {
            "model_id": promoted.artifact.model_id,
            "model_version": promoted.artifact.model_version,
            "checkpoint_sha256": promoted.artifact.checkpoint_sha256,
            "promotion_evidence_id": promoted.promotion_evidence_id,
            "reviewer_acceptance_ref": promoted.reviewer_acceptance_ref,
            "streaming_backend_requires_reload": True,
        }, now_ns=now_ns)
        return promoted

    def rollback_active_model(self, *, reviewer_acceptance_ref: str, now_ns: int):
        if self.model_governance is None:
            raise RuntimeError("model governance is not configured")
        active = self.model_governance.rollback(
            reviewer_acceptance_ref=reviewer_acceptance_ref, now_ns=now_ns,
        )
        self._record("OS_MODEL_ROLLED_BACK", {
            "model_id": active.artifact.model_id,
            "model_version": active.artifact.model_version,
            "checkpoint_sha256": active.artifact.checkpoint_sha256,
            "reviewer_acceptance_ref": active.reviewer_acceptance_ref,
            "streaming_backend_requires_reload": True,
        }, now_ns=now_ns)
        return active

    def create_wsm_session(self, session_id: str, subject_id: str):
        session = self._require_streaming_wsm().create_session(session_id, subject_id)
        return session

    def submit_wsm_observation(
        self,
        packet: PredictiveObservationPacket,
        *,
        now_ns: int,
    ):
        result = self._require_streaming_wsm().submit_observation(packet, now_ns=now_ns)
        self._record(
            "OS_WSM_STREAM_OBSERVATION",
            {
                "event_id": packet.event_id,
                "modality": packet.modality.value,
                "event_time_ns": packet.event_time_ns,
                "status": result.status.value,
            },
            now_ns=now_ns,
        )
        return result

    def submit_wsm_action(
        self,
        action: PredictiveActionRecord,
        *,
        now_ns: int,
    ):
        result = self._require_streaming_wsm().submit_action(action, now_ns=now_ns)
        self._record(
            "OS_WSM_STREAM_ACTION",
            {
                "action_id": action.action_id,
                "action_kind": action.action_kind.value,
                "executed_at_ns": action.executed_at_ns,
                "execution_receipt_ref": action.execution_receipt_ref,
                "status": result.status.value,
            },
            now_ns=now_ns,
        )
        return result

    def advance_wsm_session(
        self,
        session_id: str,
        *,
        watermark_ns: int,
        candidate_action_sequences=None,
        candidate_action_refs: Sequence[str] = (),
        horizon_ns: Sequence[int] | None = None,
    ):
        service = self._require_streaming_wsm()
        self._validate_streaming_model_identity(service)
        result = service.advance(
            session_id,
            watermark_ns=watermark_ns,
            candidate_action_sequences=candidate_action_sequences,
            candidate_action_refs=candidate_action_refs,
            horizon_ns=horizon_ns,
        )
        self._record(
            "OS_WSM_STREAM_TICK",
            {
                "session_id": session_id,
                "status": result.status.value,
                "reason": result.reason,
                "prediction_id": result.prediction.prediction_id if result.prediction else None,
                "canonical_state_mutated": False,
            },
            now_ns=watermark_ns,
        )
        return result

    def submit_predictive_observation(
        self,
        packet: PredictiveObservationPacket,
        *,
        now_ns: int,
    ):
        result = self.predictive_runtime.submit_observation(packet, now_ns=now_ns)
        self._record(
            "OS_RTJEPA_OBSERVATION_INGRESS",
            {
                "event_id": packet.event_id,
                "episode_id": packet.episode_id,
                "stream_id": packet.stream_id,
                "source_id": packet.source_id,
                "modality": packet.modality.value,
                "event_time_ns": packet.event_time_ns,
                "timestamp_uncertainty_ns": packet.timestamp_uncertainty_ns,
                "feature_schema_id": packet.feature_schema_id,
                "privacy_class": packet.privacy_class,
                "status": result.status.value,
            },
            now_ns=now_ns,
        )
        return result

    def submit_predictive_action(
        self,
        action: PredictiveActionRecord,
        *,
        now_ns: int,
    ):
        result = self.predictive_runtime.submit_action(action, now_ns=now_ns)
        self._record(
            "OS_RT_JEPA_ACTION_INGRESS",
            {
                "action_id": action.action_id,
                "episode_id": action.episode_id,
                "sequence": action.sequence,
                "action_kind": action.action_kind.value,
                "intent_ref": action.intent_ref,
                "execution_receipt_ref": action.execution_receipt_ref,
                "status": result.status.value,
            },
            now_ns=now_ns,
        )
        return result

    def drain_predictive_inputs(self, *, watermark_ns: int, max_items: int = 256):
        return self.predictive_runtime.drain_causal_inputs(watermark_ns, max_items=max_items)

    def apply_canonical_world_update(
        self,
        update: CanonicalWorldUpdate,
        *,
        expected_version: int,
        now_ns: int,
    ):
        snapshot = self.predictive_runtime.apply_canonical_observation(
            update, expected_version=expected_version
        )
        self._record(
            "OS_CANONICAL_WORLD_STATE_UPDATED",
            {
                "subject_id": snapshot.subject_id,
                "state_version": snapshot.version,
                "topology_epoch": snapshot.topology_epoch,
                "last_event_time_ns": snapshot.last_event_time_ns,
                "last_update_id": snapshot.last_update_id,
                "evidence_refs": list(update.evidence_refs),
                "source_kind": update.source_kind.value,
            },
            now_ns=now_ns,
        )
        return snapshot

    def predict_world_state(
        self,
        adapter,
        *,
        subject_id: str,
        now_ns: int,
        **predictor_inputs,
    ):
        prediction, admission = self.predictive_runtime.predict_and_admit(
            adapter,
            subject_id=subject_id,
            now_ns=now_ns,
            **predictor_inputs,
        )
        self._record(
            "OS_RT_JEPA_WSM_PREDICTION",
            {
                "prediction_id": prediction.prediction_id,
                "model_id": prediction.model_id,
                "model_version": prediction.model_version,
                "canonical_state_version": prediction.canonical_state_version,
                "topology_epoch": prediction.topology_epoch,
                "horizons_ns": [x.horizon_ns for x in prediction.horizons],
                "admitted": admission.accepted,
                "reason": admission.reason,
                "canonical_state_mutated": False,
            },
            now_ns=now_ns,
        )
        return prediction, admission

    def score_world_prediction(
        self,
        outcome: ObservedOutcome,
        *,
        model_id: str,
        calibration_limit: float,
        sensor_quality_valid: bool,
        timing_valid: bool,
        action_execution_verified: bool,
        topology_epoch_matches: bool,
        now_ns: int,
    ):
        score, diagnosis = self.predictive_runtime.score_observed_outcome(
            outcome,
            model_id=model_id,
            residual_metric_name="joint_negative_log_likelihood",
            calibration_limit=calibration_limit,
            sensor_quality_valid=sensor_quality_valid,
            timing_valid=timing_valid,
            action_execution_verified=action_execution_verified,
            topology_epoch_matches=topology_epoch_matches,
        )
        self._record(
            "OS_RT_JEPA_WSM_OUTCOME_SCORE",
            {
                "prediction_id": score.prediction_id,
                "outcome_id": score.outcome_id,
                "horizon_ns": score.horizon_ns,
                "joint_nll": score.joint_nll,
                "factorized_null_nll": score.factorized_null_nll,
                "joint_brier": score.joint_brier,
                "log_score_gain_over_factorized": score.log_score_gain_over_factorized,
                "diagnosis": [[kind.value, probability] for kind, probability in diagnosis.diagnoses],
                "structural_revision_allowed": False,
            },
            now_ns=now_ns,
        )
        return score, diagnosis

    def route_provider(
        self,
        *,
        capability: str,
        now_ns: int,
        max_heartbeat_age_ns: int,
        schema_version: str = "os.event.v1",
        local_only: bool = False,
    ) -> RegisteredProvider | None:
        return self.os_layer.route(
            capability=capability,
            now_ns=now_ns,
            max_heartbeat_age_ns=max_heartbeat_age_ns,
            schema_version=schema_version,
            local_only=local_only,
        )

    def authorize_command(
        self,
        request: CommandRequest,
        grant: CapabilityGrant,
        provider: RegisteredProvider | None,
        *,
        now_ns: int,
        confirmation: ConfirmationReceipt | None = None,
    ) -> AuthorityResult:
        """Delegate authority evaluation to CFR/OS; never dispatch the side effect."""
        result = self.os_layer.authorize(
            request, grant, provider, now_ns=now_ns, confirmation=confirmation
        )
        self._record(
            "OS_COMMAND_AUTHORITY_RESULT",
            {
                "request_id": request.request_id,
                "operation": request.operation,
                "authority_status": result.status.value,
                "reason": result.reason,
            },
            now_ns=now_ns,
        )
        return result
