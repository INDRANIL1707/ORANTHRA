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
from typing import Sequence

from .coupling import Channel, Request, TaskCapsule, Plan, compile_interaction
from .intent_command_bridge import (
    CommandBuildResult,
    IntentCommandBridge,
)
from .intent_runtime import IntentEvidence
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
from .system_fabric import SystemFabric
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
        journal: DurableJournal | None = None,
        predictive_runtime: RTJEPAWSMRuntime | None = None,
        streaming_wsm_service: object | None = None,
        model_governance: ModelGovernance | None = None,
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
        self.journal = journal
        self.predictive_runtime = predictive_runtime or RTJEPAWSMRuntime()
        self.streaming_wsm_service = streaming_wsm_service
        self.model_governance = model_governance
        if self.model_governance is not None and self.streaming_wsm_service is not None:
            self._validate_streaming_model_identity(self.streaming_wsm_service)

    def _record(self, event_type: str, payload: dict[str, object], *, now_ns: int) -> None:
        """Audit metadata only; never copy raw biometric payloads into the journal."""
        _text(event_type, "event_type")
        _uint(now_ns, "now_ns")
        if self.journal is not None:
            self.journal.append(event_type, payload, timestamp_ns=now_ns)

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
