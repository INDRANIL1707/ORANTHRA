"""ORANTHRA OS-layer reference model.

This module models the software boundary where sensorial inputs, intent
synthesis, policy, execution routing and audit receipts meet.

It is a reference implementation, not an operating-system kernel or device
driver. The purpose is to keep the ORANTHRA OS layer explicit, testable and
modular while downstream adapters remain replaceable.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Deque, Mapping, Sequence


class Modality(str, Enum):
    """Supported sensorial and system input modalities."""

    VOICE = "voice"
    GAZE = "gaze"
    GESTURE = "gesture"
    BCI = "bci"
    TOUCH = "touch"
    SYSTEM = "system"
    OPTICAL = "optical"
    APP = "app"


class Decision(str, Enum):
    """Policy outcomes for an intent proposal."""

    APPROVE = "approve"
    REQUIRE_CONFIRMATION = "require_confirmation"
    REJECT = "reject"


@dataclass(frozen=True)
class Observation:
    """A normalized sensor or system observation."""

    observation_id: str
    modality: Modality
    source: str
    captured_at_ns: int
    received_at_ns: int
    payload: Mapping[str, Any]
    confidence: float
    frame: str | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.observation_id.strip():
            raise ValueError("observation_id is required")
        if not self.source.strip():
            raise ValueError("source is required")
        if self.captured_at_ns < 0 or self.received_at_ns < 0:
            raise ValueError("timestamps must be non-negative")
        if self.received_at_ns < self.captured_at_ns:
            raise ValueError("received_at_ns must be greater than or equal to captured_at_ns")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1 inclusive")
        object.__setattr__(self, "payload", dict(self.payload))
        object.__setattr__(self, "tags", tuple(self.tags))
        if self.frame is not None and not self.frame.strip():
            raise ValueError("frame cannot be empty when provided")


@dataclass(frozen=True)
class Intent:
    """A compiled instruction candidate created from one or more observations."""

    intent_id: str
    summary: str
    objective: str
    modalities: tuple[Modality, ...]
    evidence_ids: tuple[str, ...]
    requested_action: str
    target: str | None
    parameters: Mapping[str, Any]
    confidence: float
    requires_confirmation: bool = False
    requested_latency_ms: int | None = None

    def __post_init__(self) -> None:
        if not self.intent_id.strip():
            raise ValueError("intent_id is required")
        if not self.summary.strip():
            raise ValueError("summary is required")
        if not self.objective.strip():
            raise ValueError("objective is required")
        if not self.requested_action.strip():
            raise ValueError("requested_action is required")
        if not self.modalities:
            raise ValueError("at least one modality is required")
        if not self.evidence_ids:
            raise ValueError("at least one evidence_id is required")
        if self.target is not None and not self.target.strip():
            raise ValueError("target cannot be empty when provided")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1 inclusive")
        if self.requested_latency_ms is not None and self.requested_latency_ms < 0:
            raise ValueError("requested_latency_ms must be non-negative when provided")
        object.__setattr__(self, "modalities", tuple(self.modalities))
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        object.__setattr__(self, "parameters", dict(self.parameters))


@dataclass(frozen=True)
class AuthorityDecisionRecord:
    """A policy decision for an intent."""

    intent_id: str
    decision: Decision
    reason: str
    allowed_capabilities: tuple[str, ...] = ()
    confirmation_required: bool = False

    def __post_init__(self) -> None:
        if not self.intent_id.strip():
            raise ValueError("intent_id is required")
        if not self.reason.strip():
            raise ValueError("reason is required")
        object.__setattr__(self, "allowed_capabilities", tuple(self.allowed_capabilities))


@dataclass(frozen=True)
class ExecutionReceipt:
    """Result metadata emitted after an intent is committed or blocked."""

    receipt_id: str
    intent_id: str
    status: str
    routed_to: str
    message: str
    created_at_ns: int
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.receipt_id.strip():
            raise ValueError("receipt_id is required")
        if not self.intent_id.strip():
            raise ValueError("intent_id is required")
        if not self.status.strip():
            raise ValueError("status is required")
        if not self.routed_to.strip():
            raise ValueError("routed_to is required")
        if not self.message.strip():
            raise ValueError("message is required")
        if self.created_at_ns < 0:
            raise ValueError("created_at_ns must be non-negative")
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))


@dataclass(frozen=True)
class OSLayerConfig:
    """Control-plane settings for the ORANTHRA OS layer."""

    freshness_budget_ns: int = 250_000_000
    default_latency_budget_ms: int = 1
    bus_capacity: int = 64
    confirmation_threshold: float = 0.72
    require_confirmation_for_remote_targets: bool = True
    confirmation_modalities: tuple[Modality, ...] = (Modality.BCI,)

    def __post_init__(self) -> None:
        if self.freshness_budget_ns <= 0:
            raise ValueError("freshness_budget_ns must be positive")
        if self.default_latency_budget_ms < 0:
            raise ValueError("default_latency_budget_ms must be non-negative")
        if self.bus_capacity < 1:
            raise ValueError("bus_capacity must be at least 1")
        if not 0.0 < self.confirmation_threshold <= 1.0:
            raise ValueError("confirmation_threshold must be in the interval (0, 1]")
        object.__setattr__(self, "confirmation_modalities", tuple(self.confirmation_modalities))


@dataclass
class SensorialBus:
    """A bounded per-modality FIFO bus."""

    modality: Modality
    capacity: int
    _queue: Deque[Observation] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._queue = deque(maxlen=self.capacity)

    def publish(self, observation: Observation) -> Observation:
        if observation.modality is not self.modality:
            raise ValueError(f"bus {self.modality.value} cannot accept {observation.modality.value}")
        self._queue.append(observation)
        return observation

    def latest(self) -> Observation | None:
        return self._queue[-1] if self._queue else None

    def snapshot(self) -> tuple[Observation, ...]:
        return tuple(self._queue)

    def __len__(self) -> int:
        return len(self._queue)


class ORANTHRAOSLayer:
    """Reference OS-layer orchestrator.

    The controller keeps separate buses per modality, compiles an intent from
    recent observations, applies a simple authority gate, and emits a receipt.
    """

    def __init__(self, config: OSLayerConfig | None = None):
        self.config = config or OSLayerConfig()
        self._buses = {
            modality: SensorialBus(modality=modality, capacity=self.config.bus_capacity)
            for modality in Modality
        }
        self._intents: list[Intent] = []
        self._decisions: list[AuthorityDecisionRecord] = []
        self._receipts: list[ExecutionReceipt] = []

    @property
    def buses(self) -> Mapping[Modality, SensorialBus]:
        return dict(self._buses)

    @property
    def intents(self) -> tuple[Intent, ...]:
        return tuple(self._intents)

    @property
    def decisions(self) -> tuple[AuthorityDecisionRecord, ...]:
        return tuple(self._decisions)

    @property
    def receipts(self) -> tuple[ExecutionReceipt, ...]:
        return tuple(self._receipts)

    def ingest_observation(self, observation: Observation) -> Observation:
        return self._buses[observation.modality].publish(observation)

    def latest_observations(self) -> tuple[Observation, ...]:
        return tuple(
            observation
            for bus in self._buses.values()
            for observation in bus.snapshot()
        )

    def compile_intent(
        self,
        *,
        intent_id: str,
        summary: str,
        objective: str,
        requested_action: str,
        target: str | None = None,
        parameters: Mapping[str, Any] | None = None,
        requested_latency_ms: int | None = None,
    ) -> Intent:
        observations = self.latest_observations()
        if not observations:
            raise ValueError("at least one observation is required before compiling an intent")

        fresh = tuple(
            obs for obs in observations
            if (obs.received_at_ns - obs.captured_at_ns) <= self.config.freshness_budget_ns
        )
        if not fresh:
            fresh = observations

        modalities = tuple(dict.fromkeys(obs.modality for obs in fresh))
        evidence_ids = tuple(obs.observation_id for obs in fresh)
        confidence = sum(obs.confidence for obs in fresh) / len(fresh)
        intent = Intent(
            intent_id=intent_id,
            summary=summary,
            objective=objective,
            modalities=modalities,
            evidence_ids=evidence_ids,
            requested_action=requested_action,
            target=target,
            parameters=parameters or {},
            confidence=confidence,
            requires_confirmation=False,
            requested_latency_ms=requested_latency_ms if requested_latency_ms is not None else self.config.default_latency_budget_ms,
        )
        self._intents.append(intent)
        return intent

    def decide(
        self,
        intent: Intent,
        *,
        allowed_capabilities: Sequence[str] = (),
    ) -> AuthorityDecisionRecord:
        reasons: list[str] = []
        requires_confirmation = intent.requires_confirmation

        if intent.confidence < self.config.confirmation_threshold:
            requires_confirmation = True
            reasons.append("confidence below confirmation threshold")

        if self.config.require_confirmation_for_remote_targets and intent.target:
            target_lower = intent.target.lower()
            if target_lower.startswith(("remote:", "network:", "cloud:")):
                requires_confirmation = True
                reasons.append("remote target requires confirmation")

        if any(modality in self.config.confirmation_modalities for modality in intent.modalities):
            requires_confirmation = True
            reasons.append("high-risk modality present")

        if not reasons:
            decision = Decision.APPROVE
            reason = "intent is within local authority and confidence thresholds"
        elif requires_confirmation:
            decision = Decision.REQUIRE_CONFIRMATION
            reason = "; ".join(reasons)
        else:
            decision = Decision.REJECT
            reason = "; ".join(reasons)

        record = AuthorityDecisionRecord(
            intent_id=intent.intent_id,
            decision=decision,
            reason=reason,
            allowed_capabilities=tuple(allowed_capabilities),
            confirmation_required=requires_confirmation,
        )
        self._decisions.append(record)
        return record

    def emit_receipt(
        self,
        intent: Intent,
        decision: AuthorityDecisionRecord,
        *,
        routed_to: str,
        status: str | None = None,
        message: str | None = None,
        created_at_ns: int = 0,
    ) -> ExecutionReceipt:
        if decision.intent_id != intent.intent_id:
            raise ValueError("intent and decision must refer to the same intent")
        outcome = status or decision.decision.value
        receipt = ExecutionReceipt(
            receipt_id=f"receipt::{intent.intent_id}",
            intent_id=intent.intent_id,
            status=outcome,
            routed_to=routed_to,
            message=message or decision.reason,
            created_at_ns=created_at_ns,
            evidence_ids=intent.evidence_ids,
        )
        self._receipts.append(receipt)
        return receipt
