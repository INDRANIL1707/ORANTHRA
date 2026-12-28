"""Compute-puck composition path for NIRA -> IIPE -> OS hypothesis inbox.

The pipeline composes already-validated modality services. NIRA outputs are
projected through explicit, versioned adapters into IIPE as neural_evidence.
IIPE outputs are mapped to canonical OS IntentHypothesis proposals. The optional
OS sink is proposal-only; no method in this module invokes IntentCommandBridge,
IntentArbiter, capabilities, permits or provider execution.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import threading
from typing import Mapping, Protocol, Sequence

from oranthra.hypothesis_runtime import (
    HypothesisAdmission,
    IntentHypothesis,
)
from oranthra.nira.runtime import (
    NIRAInferenceService,
    NIRAProcessResult,
    NIRAResultStatus,
    NIRAWindowAssessment,
    NIRAWindowInput,
)

from .hypothesis import IIPEIntentHypothesisAdapter
from .nira_adapter import NIRAIIPEFeatureAdapter
from .streaming import (
    IIPEAdvanceResult,
    IIPEEventAssessment,
    IIPEInputEvent,
    IIPEStreamingService,
)


@dataclass(frozen=True)
class ProjectedNIRAFeatures:
    features: tuple[float, ...]
    feature_mask: tuple[bool, ...]
    projection_ref: str

    def __post_init__(self) -> None:
        if not self.features or len(self.features) != len(self.feature_mask):
            raise ValueError("projected feature and mask dimensions must match and be non-empty")
        if any(not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(float(value))
               for value in self.features):
            raise ValueError("projected features must be finite numeric values")
        if any(not isinstance(value, bool) for value in self.feature_mask):
            raise ValueError("feature_mask must contain booleans")
        if not any(self.feature_mask):
            raise ValueError("at least one projected feature must be valid")
        if not isinstance(self.projection_ref, str) or not self.projection_ref.strip():
            raise ValueError("projection_ref must be a versioned, non-empty reference")


class NIRAEmbeddingProjector(Protocol):
    """A reviewed, dimension-explicit projection from NIRA embedding to IIPE space."""

    feature_dim: int
    feature_schema_id: str
    projection_ref: str

    def project(self, embedding: Sequence[float]) -> ProjectedNIRAFeatures:
        ...


@dataclass(frozen=True)
class IdentityNIRAEmbeddingProjector:
    """Explicit identity map, permitted only for exactly matching dimensions."""

    feature_dim: int
    feature_schema_id: str
    projection_ref: str = "identity"

    def __post_init__(self) -> None:
        if isinstance(self.feature_dim, bool) or not isinstance(self.feature_dim, int) or self.feature_dim < 1:
            raise ValueError("feature_dim must be a positive integer")
        if not isinstance(self.feature_schema_id, str) or not self.feature_schema_id.strip():
            raise ValueError("feature_schema_id must be non-empty")
        if not isinstance(self.projection_ref, str) or not self.projection_ref.strip():
            raise ValueError("projection_ref must be non-empty")

    def project(self, embedding: Sequence[float]) -> ProjectedNIRAFeatures:
        values = tuple(embedding)
        if len(values) != self.feature_dim:
            raise ValueError(
                f"identity projection requires embedding dimension {self.feature_dim}; got {len(values)}"
            )
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            for value in values
        ):
            raise ValueError("NIRA embedding must contain finite numeric values")
        return ProjectedNIRAFeatures(
            features=tuple(float(value) for value in values),
            feature_mask=tuple(True for _ in values),
            projection_ref=self.projection_ref,
        )


class IntentHypothesisSink(Protocol):
    def submit_intent_hypothesis(
        self,
        hypothesis: IntentHypothesis,
        *,
        now_ns: int,
    ) -> HypothesisAdmission:
        ...


@dataclass(frozen=True)
class NIRAIngressResult:
    nira_result: NIRAProcessResult
    iipe_ingest_status: str | None
    input_event: IIPEInputEvent | None
    projection_ref: str | None
    projection_error: str | None = None
    projection_pending: bool = False


@dataclass(frozen=True)
class InteractionPipelineTick:
    iipe_result: IIPEAdvanceResult
    hypotheses: tuple[IntentHypothesis, ...]
    admissions: tuple[HypothesisAdmission, ...]
    projection_retries: tuple[NIRAIngressResult, ...] = ()


class ORANTHRAInteractionPipeline:
    """Composition root for compute-puck neural/somatic-to-interaction inference."""

    def __init__(
        self,
        *,
        nira_services: Mapping[str, NIRAInferenceService],
        projectors: Mapping[str, NIRAEmbeddingProjector],
        iipe_service: IIPEStreamingService,
        hypothesis_adapter: IIPEIntentHypothesisAdapter,
        run_id: str,
        hypothesis_sink: IntentHypothesisSink | None = None,
        max_pending_projections: int = 512,
    ) -> None:
        if not isinstance(nira_services, Mapping) or not nira_services:
            raise ValueError("nira_services must be a non-empty modality map")
        if not isinstance(projectors, Mapping):
            raise ValueError("projectors must be a modality map")
        if set(nira_services) != set(projectors):
            raise ValueError("every NIRA modality must have exactly one explicit embedding projector")
        if not isinstance(iipe_service, IIPEStreamingService):
            raise ValueError("iipe_service must be IIPEStreamingService")
        if not isinstance(hypothesis_adapter, IIPEIntentHypothesisAdapter):
            raise ValueError("hypothesis_adapter must be IIPEIntentHypothesisAdapter")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be non-empty")
        if (
            isinstance(max_pending_projections, bool)
            or not isinstance(max_pending_projections, int)
            or max_pending_projections < 1
        ):
            raise ValueError("max_pending_projections must be a positive integer")

        services: dict[str, NIRAInferenceService] = {}
        adapters: dict[str, NIRAIIPEFeatureAdapter] = {}
        for modality, service in nira_services.items():
            if modality not in {"eeg", "semg"}:
                raise ValueError(f"unsupported NIRA modality key: {modality}")
            if not isinstance(service, NIRAInferenceService):
                raise ValueError(f"NIRA service for {modality} has the wrong type")
            if service.model.config.modality != modality:
                raise ValueError(f"NIRA service key {modality} differs from its model modality")
            if service.model.config.interaction_evidence_eligible is not True:
                raise ValueError(
                    f"NIRA service {modality} is not approved for IIPE interaction evidence"
                )
            projector = projectors[modality]
            if not callable(getattr(projector, "project", None)):
                raise ValueError(f"projector for {modality} must expose project(embedding)")
            if getattr(projector, "feature_dim", None) != iipe_service.model.config.feature_dim:
                raise ValueError(
                    f"{modality} projector output dimension must equal IIPE feature_dim"
                )
            feature_schema_id = getattr(projector, "feature_schema_id", None)
            projection_ref = getattr(projector, "projection_ref", None)
            if not isinstance(feature_schema_id, str) or not feature_schema_id.strip():
                raise ValueError(f"{modality} projector must publish feature_schema_id")
            if not isinstance(projection_ref, str) or not projection_ref.strip():
                raise ValueError(f"{modality} projector must publish projection_ref")
            dry_run = projector.project(tuple(0.0 for _ in range(service.model.config.hidden_dim)))
            if not isinstance(dry_run, ProjectedNIRAFeatures):
                raise ValueError(f"{modality} projector must return ProjectedNIRAFeatures")
            if len(dry_run.features) != iipe_service.model.config.feature_dim:
                raise ValueError(f"{modality} projector dry-run output dimension differs from IIPE")
            if dry_run.projection_ref != projection_ref:
                raise ValueError(f"{modality} projector dry-run reference differs from configured projection_ref")
            source_label = f"nira_{modality}"
            event_type_label = f"nira_{modality}_window"
            if source_label not in iipe_service.indices["source"]:
                raise ValueError(f"IIPE source vocabulary missing {source_label}")
            if event_type_label not in iipe_service.indices["event_type"]:
                raise ValueError(f"IIPE event vocabulary missing {event_type_label}")
            if "neural_evidence" not in iipe_service.indices["evidence_role"]:
                raise ValueError("IIPE evidence-role vocabulary must include neural_evidence")
            services[modality] = service
            adapters[modality] = NIRAIIPEFeatureAdapter(
                source_label=source_label,
                event_type_label=event_type_label,
                feature_schema_id=f"{feature_schema_id}@{projection_ref}",
                feature_dim=iipe_service.model.config.feature_dim,
            )

        if hypothesis_sink is not None and not callable(
            getattr(hypothesis_sink, "submit_intent_hypothesis", None)
        ):
            raise ValueError("hypothesis_sink must expose submit_intent_hypothesis")

        self.nira_services = dict(services)
        self.projectors = dict(projectors)
        self.nira_adapters = adapters
        self.iipe_service = iipe_service
        self.hypothesis_adapter = hypothesis_adapter
        self.hypothesis_sink = hypothesis_sink
        self.run_id = run_id
        self.max_pending_projections = max_pending_projections
        self._sessions: dict[str, int] = {}
        self._session_locks: dict[str, threading.RLock] = {}
        self._pending_projections: dict[tuple[str, str], tuple[str, NIRAWindowAssessment]] = {}
        self._projection_reservations = 0
        self._lock = threading.RLock()

    def create_session(
        self,
        session_id: str,
        *,
        calibration_refs: Mapping[str, str],
        started_at_ns: int,
    ) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if isinstance(started_at_ns, bool) or not isinstance(started_at_ns, int) or started_at_ns < 0:
            raise ValueError("started_at_ns must be non-negative")
        if not isinstance(calibration_refs, Mapping) or set(calibration_refs) != set(self.nira_services):
            raise ValueError("calibration_refs must name every configured NIRA modality exactly once")
        for modality, calibration_ref in calibration_refs.items():
            if not isinstance(calibration_ref, str) or not calibration_ref.strip():
                raise ValueError(f"calibration reference for {modality} must be non-empty")
        with self._lock:
            if session_id in self._sessions:
                raise ValueError("interaction pipeline session already exists")
            self.iipe_service.create_session(session_id, started_at_ns=started_at_ns)
            created: list[NIRAInferenceService] = []
            try:
                for modality, service in self.nira_services.items():
                    service.create_session(
                        session_id,
                        calibration_ref=calibration_refs[modality],
                        started_at_ns=started_at_ns,
                    )
                    created.append(service)
            except Exception:
                for service in created:
                    service.close_session(session_id)
                self.iipe_service.close_session(session_id)
                raise
            self._sessions[session_id] = started_at_ns
            self._session_locks[session_id] = threading.RLock()

    def ingest_interaction_event(self, event: IIPEInputEvent) -> str:
        """Ingest non-neural voice/gaze/gesture/context evidence into IIPE."""
        with self._lock:
            if event.session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {event.session_id}")
        return self.iipe_service.ingest(event)

    def _project_and_ingest(
        self,
        assessment: NIRAWindowAssessment,
        *,
        modality: str,
    ) -> tuple[IIPEInputEvent, str, str]:
        projector = self.projectors[modality]
        adapter = self.nira_adapters[modality]
        projection = projector.project(assessment.embedding)
        if not isinstance(projection, ProjectedNIRAFeatures):
            raise ValueError("projector must return ProjectedNIRAFeatures")
        if len(projection.features) != self.iipe_service.model.config.feature_dim:
            raise ValueError("projector output dimension changed after pipeline construction")
        if projection.projection_ref != projector.projection_ref:
            raise ValueError("projector output reference changed after pipeline construction")
        event = adapter.adapt(
            assessment,
            projected_features=projection.features,
            feature_mask=projection.feature_mask,
        )
        ingest_status = self.iipe_service.ingest(event)
        return event, ingest_status, projection.projection_ref

    def process_nira_window(
        self,
        window: NIRAWindowInput,
        *,
        now_ns: int,
    ) -> NIRAIngressResult:
        with self._lock:
            session_lock = self._session_locks.get(window.session_id)
        if session_lock is None:
            raise KeyError(f"unknown pipeline session: {window.session_id}")
        with session_lock:
            return self._process_nira_window_locked(window, now_ns=now_ns)

    def _process_nira_window_locked(
        self,
        window: NIRAWindowInput,
        *,
        now_ns: int,
    ) -> NIRAIngressResult:
        with self._lock:
            if window.session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {window.session_id}")
            service = self.nira_services.get(window.modality)
            if len(self._pending_projections) + self._projection_reservations >= self.max_pending_projections:
                rejected = NIRAProcessResult(
                    NIRAResultStatus.REJECTED,
                    "projection_retry_queue_full",
                )
                return NIRAIngressResult(rejected, None, None, None, "projection retry queue is full")
            self._projection_reservations += 1
        if service is None:
            with self._lock:
                self._projection_reservations -= 1
            raise ValueError(f"no resident NIRA model for modality {window.modality}")

        try:
            nira_result = service.process_window(window, now_ns=now_ns)
            if nira_result.status is NIRAResultStatus.REJECTED:
                return NIRAIngressResult(nira_result, None, None, None)
            assessment = nira_result.assessment
            if assessment is None:
                raise RuntimeError("NIRA shadow assessment status has no assessment payload")
            try:
                event, ingest_status, projection_ref = self._project_and_ingest(
                    assessment,
                    modality=window.modality,
                )
                if ingest_status == "backpressure":
                    key = (window.session_id, assessment.window_id)
                    with self._lock:
                        self._pending_projections[key] = (window.modality, assessment)
                    return NIRAIngressResult(
                        nira_result=nira_result,
                        iipe_ingest_status=ingest_status,
                        input_event=event,
                        projection_ref=projection_ref,
                        projection_error="IIPE ingress queue is at capacity",
                        projection_pending=True,
                    )
                return NIRAIngressResult(
                    nira_result=nira_result,
                    iipe_ingest_status=ingest_status,
                    input_event=event,
                    projection_ref=projection_ref,
                )
            except Exception as exc:
                key = (window.session_id, assessment.window_id)
                with self._lock:
                    self._pending_projections[key] = (window.modality, assessment)
                return NIRAIngressResult(
                    nira_result=nira_result,
                    iipe_ingest_status=None,
                    input_event=None,
                    projection_ref=None,
                    projection_error=str(exc),
                    projection_pending=True,
                )
        finally:
            with self._lock:
                self._projection_reservations -= 1

    def retry_projection(
        self,
        session_id: str,
        window_id: str,
        *,
        now_ns: int,
    ) -> NIRAIngressResult:
        with self._lock:
            session_lock = self._session_locks.get(session_id)
        if session_lock is None:
            raise KeyError(f"unknown pipeline session: {session_id}")
        with session_lock:
            return self._retry_projection_locked(
                session_id, window_id, now_ns=now_ns
            )

    def _retry_projection_locked(
        self,
        session_id: str,
        window_id: str,
        *,
        now_ns: int,
    ) -> NIRAIngressResult:
        """Retry an accepted NIRA assessment whose IIPE projection previously failed."""
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        key = (session_id, window_id)
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {session_id}")
            pending = self._pending_projections.get(key)
        if pending is None:
            raise KeyError(f"no pending projection for {session_id}/{window_id}")
        modality, assessment = pending
        nira_result = NIRAProcessResult(
            NIRAResultStatus.SHADOW_ASSESSMENT,
            "previously accepted NIRA assessment awaiting IIPE projection",
            assessment,
        )
        if now_ns >= assessment.expires_at_ns:
            with self._lock:
                self._pending_projections.pop(key, None)
            return NIRAIngressResult(
                nira_result, None, None, None,
                projection_error="accepted NIRA assessment expired before projection retry",
                projection_pending=False,
            )
        try:
            event, ingest_status, projection_ref = self._project_and_ingest(
                assessment,
                modality=modality,
            )
        except Exception as exc:
            return NIRAIngressResult(
                nira_result, None, None, None,
                projection_error=str(exc),
                projection_pending=True,
            )
        if ingest_status != "backpressure":
            with self._lock:
                self._pending_projections.pop(key, None)
        return NIRAIngressResult(
            nira_result=nira_result,
            iipe_ingest_status=ingest_status,
            input_event=event,
            projection_ref=projection_ref,
            projection_pending=ingest_status == "backpressure",
        )

    @property
    def pending_projection_count(self) -> int:
        with self._lock:
            return len(self._pending_projections)

    def advance(
        self,
        session_id: str,
        *,
        watermark_ns: int,
        max_events: int = 256,
    ) -> InteractionPipelineTick:
        with self._lock:
            session_lock = self._session_locks.get(session_id)
        if session_lock is None:
            raise KeyError(f"unknown pipeline session: {session_id}")
        with session_lock:
            return self._advance_session_locked(
                session_id,
                watermark_ns=watermark_ns,
                max_events=max_events,
            )

    def _advance_session_locked(
        self,
        session_id: str,
        *,
        watermark_ns: int,
        max_events: int = 256,
    ) -> InteractionPipelineTick:
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {session_id}")
        # No event whose uncertainty interval is closed by this watermark may
        # be silently skipped because a prior NIRA->IIPE projection was queued.
        with self._lock:
            due_pending = [
                (key[1], value[0], value[1])
                for key, value in self._pending_projections.items()
                if key[0] == session_id
                and value[1].event_time_ns + value[1].timestamp_uncertainty_ns <= watermark_ns
            ]
        projection_retries: list[NIRAIngressResult] = []
        for window_id, _modality, _assessment in due_pending:
            retry = self.retry_projection(
                session_id, window_id, now_ns=watermark_ns
            )
            projection_retries.append(retry)
            if retry.projection_pending:
                raise RuntimeError(
                    f"cannot commit watermark {watermark_ns}: NIRA window {window_id} "
                    "is still awaiting IIPE ingress; drain earlier events or resolve the projector"
                )
        with self._lock:
            unresolved_due = [
                key[1] for key, value in self._pending_projections.items()
                if key[0] == session_id
                and value[1].event_time_ns + value[1].timestamp_uncertainty_ns <= watermark_ns
            ]
        if unresolved_due:
            raise RuntimeError(
                "cannot advance IIPE watermark while NIRA evidence remains pending: "
                + ", ".join(unresolved_due)
            )
        result = self.iipe_service.advance(
            session_id,
            watermark_ns=watermark_ns,
            max_events=max_events,
        )
        hypotheses = tuple(
            self.hypothesis_adapter.adapt(
                assessment,
                run_id=self.run_id,
                now_ns=watermark_ns,
            )
            for assessment in result.assessments
        )
        admissions: tuple[HypothesisAdmission, ...] = ()
        if self.hypothesis_sink is not None:
            admissions = tuple(
                self.hypothesis_sink.submit_intent_hypothesis(
                    hypothesis,
                    now_ns=watermark_ns,
                )
                for hypothesis in hypotheses
            )
        return InteractionPipelineTick(
            result,
            hypotheses,
            admissions,
            tuple(projection_retries),
        )

    def reset_session(
        self,
        session_id: str,
        *,
        calibration_refs: Mapping[str, str],
        now_ns: int,
        reason: str,
    ) -> None:
        with self._lock:
            session_lock = self._session_locks.get(session_id)
        if session_lock is None:
            raise KeyError(f"unknown pipeline session: {session_id}")
        with session_lock:
            self._reset_session_locked(
                session_id,
                calibration_refs=calibration_refs,
                now_ns=now_ns,
                reason=reason,
            )

    def _reset_session_locked(
        self,
        session_id: str,
        *,
        calibration_refs: Mapping[str, str],
        now_ns: int,
        reason: str,
    ) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason is required")
        if isinstance(now_ns, bool) or not isinstance(now_ns, int) or now_ns < 0:
            raise ValueError("now_ns must be non-negative")
        if not isinstance(calibration_refs, Mapping) or set(calibration_refs) != set(self.nira_services):
            raise ValueError("calibration_refs must name every NIRA modality exactly once")
        if any(not isinstance(value, str) or not value.strip() for value in calibration_refs.values()):
            raise ValueError("calibration references must be non-empty")
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {session_id}")
            for modality, service in self.nira_services.items():
                service.reset_session(
                    session_id,
                    calibration_ref=calibration_refs[modality],
                    now_ns=now_ns,
                )
            self.iipe_service.reset_session(
                session_id,
                reason=reason,
                now_ns=now_ns,
            )
            self._pending_projections = {
                key: value for key, value in self._pending_projections.items()
                if key[0] != session_id
            }
            self._sessions[session_id] = now_ns

    def close_session(self, session_id: str) -> None:
        with self._lock:
            session_lock = self._session_locks.get(session_id)
        if session_lock is None:
            raise KeyError(f"unknown pipeline session: {session_id}")
        with session_lock:
            self._close_session_locked(session_id)

    def _close_session_locked(self, session_id: str) -> None:
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {session_id}")
            for service in self.nira_services.values():
                service.close_session(session_id)
            self.iipe_service.close_session(session_id)
            self._pending_projections = {
                key: value for key, value in self._pending_projections.items()
                if key[0] != session_id
            }
            del self._sessions[session_id]
            self._session_locks.pop(session_id, None)


__all__ = [
    "ProjectedNIRAFeatures",
    "NIRAEmbeddingProjector",
    "IdentityNIRAEmbeddingProjector",
    "IntentHypothesisSink",
    "NIRAIngressResult",
    "InteractionPipelineTick",
    "ORANTHRAInteractionPipeline",
]
