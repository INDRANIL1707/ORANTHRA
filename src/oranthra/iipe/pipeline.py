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


@dataclass(frozen=True)
class InteractionPipelineTick:
    iipe_result: IIPEAdvanceResult
    hypotheses: tuple[IntentHypothesis, ...]
    admissions: tuple[HypothesisAdmission, ...]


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

        services: dict[str, NIRAInferenceService] = {}
        adapters: dict[str, NIRAIIPEFeatureAdapter] = {}
        for modality, service in nira_services.items():
            if modality not in {"eeg", "semg"}:
                raise ValueError(f"unsupported NIRA modality key: {modality}")
            if not isinstance(service, NIRAInferenceService):
                raise ValueError(f"NIRA service for {modality} has the wrong type")
            if service.model.config.modality != modality:
                raise ValueError(f"NIRA service key {modality} differs from its model modality")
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
        self._sessions: dict[str, int] = {}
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
            created: list[tuple[NIRAInferenceService, str]] = []
            try:
                for modality, service in self.nira_services.items():
                    service.create_session(
                        session_id,
                        calibration_ref=calibration_refs[modality],
                        started_at_ns=started_at_ns,
                    )
                    created.append((service, calibration_refs[modality]))
            except Exception:
                # Roll back service state that has been created. The IIPE session
                # remains resettable and cannot be reused through this pipeline.
                for service, calibration_ref in created:
                    service.reset_session(
                        session_id,
                        calibration_ref=calibration_ref,
                        now_ns=started_at_ns,
                    )
                self.iipe_service.reset_session(
                    session_id,
                    reason="pipeline_session_creation_rollback",
                    now_ns=started_at_ns,
                )
                raise
            self._sessions[session_id] = started_at_ns

    def ingest_interaction_event(self, event: IIPEInputEvent) -> str:
        """Ingest non-neural voice/gaze/gesture/context evidence into IIPE."""
        with self._lock:
            if event.session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {event.session_id}")
        return self.iipe_service.ingest(event)

    def process_nira_window(
        self,
        window: NIRAWindowInput,
        *,
        now_ns: int,
    ) -> NIRAIngressResult:
        with self._lock:
            if window.session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {window.session_id}")
            service = self.nira_services.get(window.modality)
            projector = self.projectors.get(window.modality)
            adapter = self.nira_adapters.get(window.modality)
        if service is None or projector is None or adapter is None:
            raise ValueError(f"no resident NIRA model/projector for modality {window.modality}")

        nira_result = service.process_window(window, now_ns=now_ns)
        if nira_result.status is NIRAResultStatus.REJECTED:
            return NIRAIngressResult(nira_result, None, None, None)
        assessment = nira_result.assessment
        if assessment is None:
            raise RuntimeError("NIRA shadow assessment status has no assessment payload")

        projection = projector.project(assessment.embedding)
        if not isinstance(projection, ProjectedNIRAFeatures):
            raise ValueError("projector must return ProjectedNIRAFeatures")
        if len(projection.features) != self.iipe_service.model.config.feature_dim:
            raise ValueError("projector output dimension changed after pipeline construction")
        if not isinstance(projection.projection_ref, str) or not projection.projection_ref.strip():
            raise ValueError("projector output must carry a projection reference")

        event = adapter.adapt(
            assessment,
            projected_features=projection.features,
            feature_mask=projection.feature_mask,
        )
        ingest_status = self.iipe_service.ingest(event)
        return NIRAIngressResult(
            nira_result=nira_result,
            iipe_ingest_status=ingest_status,
            input_event=event,
            projection_ref=projection.projection_ref,
        )

    def advance(
        self,
        session_id: str,
        *,
        watermark_ns: int,
        max_events: int = 256,
    ) -> InteractionPipelineTick:
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"unknown pipeline session: {session_id}")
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
        return InteractionPipelineTick(result, hypotheses, admissions)

    def reset_session(
        self,
        session_id: str,
        *,
        calibration_refs: Mapping[str, str],
        now_ns: int,
        reason: str,
    ) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason is required")
        if not isinstance(calibration_refs, Mapping) or set(calibration_refs) != set(self.nira_services):
            raise ValueError("calibration_refs must name every NIRA modality exactly once")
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
            self._sessions[session_id] = now_ns


__all__ = [
    "ProjectedNIRAFeatures",
    "NIRAEmbeddingProjector",
    "IdentityNIRAEmbeddingProjector",
    "IntentHypothesisSink",
    "NIRAIngressResult",
    "InteractionPipelineTick",
    "ORANTHRAInteractionPipeline",
]
