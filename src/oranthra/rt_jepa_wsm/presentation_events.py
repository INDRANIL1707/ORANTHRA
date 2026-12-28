"""Append-only causal ledger for semantic presentation and measured output events.

This ledger records proposals, deterministic admissions, compositor commits,
scanout receipts, optical metrology, subsequent observations and task outcomes.
It never enables a source, writes display registers or grants action authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import re
import threading
from typing import Any, Mapping


class PresentationEventKind(str, Enum):
    PRESENTATION_PROPOSED = "PRESENTATION_PROPOSED"
    PRESENTATION_ADMITTED = "PRESENTATION_ADMITTED"
    PRESENTATION_REJECTED = "PRESENTATION_REJECTED"
    COMPOSITOR_COMMITTED = "COMPOSITOR_COMMITTED"
    SCANOUT_RECEIPT = "SCANOUT_RECEIPT"
    NONVISUAL_OUTPUT_RECEIPT = "NONVISUAL_OUTPUT_RECEIPT"
    OPTICAL_MEASUREMENT = "OPTICAL_MEASUREMENT"
    SUBSEQUENT_RESPONSE = "SUBSEQUENT_RESPONSE"
    OUTCOME_ASSESSMENT = "OUTCOME_ASSESSMENT"


_EXPECTED_TIME = {
    PresentationEventKind.PRESENTATION_PROPOSED: "DECISION_TIME",
    PresentationEventKind.PRESENTATION_ADMITTED: "DECISION_TIME",
    PresentationEventKind.PRESENTATION_REJECTED: "DECISION_TIME",
    PresentationEventKind.COMPOSITOR_COMMITTED: "COMMIT_TIME",
    PresentationEventKind.SCANOUT_RECEIPT: "SCANOUT_TIME",
    PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT: "OUTPUT_TIME",
    PresentationEventKind.OPTICAL_MEASUREMENT: "MEASUREMENT_TIME",
    PresentationEventKind.SUBSEQUENT_RESPONSE: "CAPTURE_TIME",
    PresentationEventKind.OUTCOME_ASSESSMENT: "ASSESSMENT_TIME",
}
_DIGEST = re.compile(r"^[a-f0-9]{64}$")
_FORBIDDEN = {
    "source_enable", "laser_current_ma", "driver_register_writes",
    "scanout_control_registers", "raw_phase_command", "raw_scan_waveform",
}
_COMPONENTS = {
    "IIPE", "INTERACTION_COMPILER", "ODE_ADMISSION", "COMPOSITOR",
    "DISPLAY_CONTROLLER", "INTERACTION_OUTPUT_PROVIDER", "OPTICAL_METROLOGY", "OIS",
    "TASK_OUTCOME_ASSESSOR",
}
_EVIDENCE_CLASSES = {
    "SYSTEM_RECORDED", "SIMULATED", "MEASURED_BENCH", "MEASURED_USER",
    "DERIVED", "INDEPENDENTLY_REPRODUCED",
}
_PRIVACY_CLASSES = {"PUBLIC", "PERSONAL", "SENSITIVE", "BIOMETRIC", "SAFETY_CRITICAL"}
_STAGE_PRODUCERS = {
    PresentationEventKind.PRESENTATION_PROPOSED: {"IIPE", "INTERACTION_COMPILER"},
    PresentationEventKind.PRESENTATION_ADMITTED: {"ODE_ADMISSION", "INTERACTION_OUTPUT_PROVIDER"},
    PresentationEventKind.PRESENTATION_REJECTED: {"ODE_ADMISSION", "INTERACTION_OUTPUT_PROVIDER"},
    PresentationEventKind.COMPOSITOR_COMMITTED: {"COMPOSITOR"},
    PresentationEventKind.SCANOUT_RECEIPT: {"DISPLAY_CONTROLLER"},
    PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT: {"INTERACTION_OUTPUT_PROVIDER"},
    PresentationEventKind.OPTICAL_MEASUREMENT: {"OPTICAL_METROLOGY"},
    PresentationEventKind.SUBSEQUENT_RESPONSE: {"OIS"},
    PresentationEventKind.OUTCOME_ASSESSMENT: {"TASK_OUTCOME_ASSESSOR"},
}


def _contains_forbidden(value: Any) -> bool:
    if isinstance(value, Mapping):
        return any(
            key in _FORBIDDEN or _contains_forbidden(nested)
            for key, nested in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_forbidden(item) for item in value)
    return False


@dataclass(frozen=True)
class LedgerAppendResult:
    inserted: bool
    event_id: str
    event_digest: str
    reason: str


class PresentationLifecycleLedger:
    """Thread-safe append-only event ledger with plan-local causal validation.

    Parent references outside this ledger may refer to intent/task/sensor events.
    Required presentation-lifecycle parents must, however, be present in this
    ledger. Numeric event times are never compared across different clocks.
    Causal parent IDs, clock identity/epoch and uncertainty remain explicit.
    """

    def __init__(self) -> None:
        self._events: dict[str, dict[str, Any]] = {}
        self._digests: dict[str, str] = {}
        self._producer_sequences: dict[tuple[str, str, str, str], int] = {}
        self._lock = threading.RLock()

    @staticmethod
    def _nonempty(value: Any, name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
        return value

    @staticmethod
    def _uint(value: Any, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
        return value

    @classmethod
    def _validate_shape(cls, event: Mapping[str, Any]) -> tuple[PresentationEventKind, str]:
        if not isinstance(event, Mapping):
            raise ValueError("event must be a mapping")
        if _contains_forbidden(event):
            raise ValueError("presentation event cannot contain low-level optical controls")
        required = (
            "schema_version", "event_id", "episode_id", "trace_id", "plan_id",
            "event_kind", "producer", "producer_sequence", "event_time",
            "ingest_time", "causal_parent_ids", "effect_state", "evidence_class",
            "privacy_class",
        )
        missing = [name for name in required if name not in event]
        if missing:
            raise ValueError(f"missing required fields: {missing}")
        if event["schema_version"] != "oranthra.presentation.event.v1":
            raise ValueError("unsupported presentation event schema")
        for name in ("event_id", "episode_id", "trace_id", "plan_id"):
            cls._nonempty(event[name], name)
        try:
            kind = PresentationEventKind(event["event_kind"])
        except ValueError as exc:
            raise ValueError("unknown presentation event kind") from exc

        producer = event["producer"]
        if not isinstance(producer, Mapping):
            raise ValueError("producer must be an object")
        cls._nonempty(producer.get("producer_id"), "producer_id")
        component = cls._nonempty(producer.get("component"), "producer.component")
        if component not in _COMPONENTS or component not in _STAGE_PRODUCERS[kind]:
            raise ValueError(f"producer component {component} is invalid for {kind.value}")
        sequence = cls._uint(event["producer_sequence"], "producer_sequence")
        if event["evidence_class"] not in _EVIDENCE_CLASSES:
            raise ValueError("unknown evidence_class")
        if event["privacy_class"] not in _PRIVACY_CLASSES:
            raise ValueError("unknown privacy_class")

        for time_name in ("event_time", "ingest_time"):
            timing = event[time_name]
            if not isinstance(timing, Mapping):
                raise ValueError(f"{time_name} must be an object")
            cls._uint(timing.get("time_ns"), f"{time_name}.time_ns")
            cls._uint(timing.get("uncertainty_ns"), f"{time_name}.uncertainty_ns")
            cls._nonempty(timing.get("clock_id"), f"{time_name}.clock_id")
            cls._nonempty(timing.get("clock_epoch"), f"{time_name}.clock_epoch")
        semantics = cls._nonempty(event["event_time"].get("semantics"), "event_time.semantics")
        if semantics != _EXPECTED_TIME[kind]:
            raise ValueError(f"{kind.value} requires { _EXPECTED_TIME[kind] } semantics")

        parents = event["causal_parent_ids"]
        if not isinstance(parents, (list, tuple)) or any(not isinstance(x, str) or not x.strip() for x in parents):
            raise ValueError("causal_parent_ids must contain non-empty strings")
        if len(parents) != len(set(parents)):
            raise ValueError("causal_parent_ids must be unique")

        effect = cls._nonempty(event["effect_state"], "effect_state")
        expected_effects = {
            PresentationEventKind.PRESENTATION_PROPOSED: {"PROPOSED"},
            PresentationEventKind.PRESENTATION_ADMITTED: {"ADMITTED"},
            PresentationEventKind.PRESENTATION_REJECTED: {"DENIED", "DEFERRED"},
            PresentationEventKind.COMPOSITOR_COMMITTED: {"COMMITTED"},
            PresentationEventKind.SCANOUT_RECEIPT: {"SCANNED_OUT", "UNKNOWN"},
            PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT: {"OUTPUT_REPORTED", "UNKNOWN"},
            PresentationEventKind.OPTICAL_MEASUREMENT: {"MEASURED", "UNKNOWN"},
            PresentationEventKind.SUBSEQUENT_RESPONSE: {"RESPONSE_OBSERVED", "UNKNOWN"},
            PresentationEventKind.OUTCOME_ASSESSMENT: {"OUTCOME_ASSESSED"},
        }
        if effect not in expected_effects[kind]:
            raise ValueError(f"effect_state {effect} is invalid for {kind.value}")

        if kind is PresentationEventKind.PRESENTATION_PROPOSED:
            action = event.get("semantic_action")
            required_action = (
                "modality", "content_ref", "anchor_mode", "target_frame_id",
                "region", "detail_class", "focus_class", "priority",
                "expires_at_ns", "explicit_fallback_refs",
            )
            if not isinstance(action, Mapping):
                raise ValueError("presentation proposal requires semantic_action")
            missing_action = [name for name in required_action if name not in action]
            if missing_action:
                raise ValueError(f"semantic_action missing fields: {missing_action}")
            if isinstance(action["priority"], bool) or not isinstance(action["priority"], int) or not 0 <= action["priority"] <= 10:
                raise ValueError("semantic action priority must be an integer in [0,10]")
            cls._uint(action["expires_at_ns"], "semantic_action.expires_at_ns")
            cls._nonempty(action["content_ref"], "semantic_action.content_ref")
            fallback_refs = action["explicit_fallback_refs"]
            if not isinstance(fallback_refs, (list, tuple)) or any(not isinstance(x, str) or not x.strip() for x in fallback_refs):
                raise ValueError("explicit_fallback_refs must contain non-empty references")
            if len(fallback_refs) != len(set(fallback_refs)):
                raise ValueError("explicit_fallback_refs must be unique")

        if kind is PresentationEventKind.OPTICAL_MEASUREMENT:
            if event.get("evidence_class") not in {
                "MEASURED_BENCH", "MEASURED_USER", "INDEPENDENTLY_REPRODUCED"
            }:
                raise ValueError("optical measurement requires measured evidence class")
            if not isinstance(event.get("raw_artifact_sha256"), str) or not _DIGEST.fullmatch(event["raw_artifact_sha256"]):
                raise ValueError("optical measurement requires raw artifact SHA-256")
            if not isinstance(event.get("optical_configuration_sha256"), str) or not _DIGEST.fullmatch(event["optical_configuration_sha256"]):
                raise ValueError("optical measurement requires optical configuration SHA-256")
            if not event.get("calibration_refs"):
                raise ValueError("optical measurement requires calibration references")
        if kind is PresentationEventKind.PRESENTATION_ADMITTED:
            admission = event.get("admission")
            if not isinstance(admission, Mapping) or admission.get("decision") != "ADMITTED":
                raise ValueError("admitted event requires an ADMITTED admission record")
            optical_config = event.get("optical_configuration_sha256")
            optical_calibrations = event.get("calibration_refs")
            provider_config = event.get("provider_configuration_sha256")
            provider_calibrations = event.get("provider_calibration_refs")
            optical_valid = (
                isinstance(optical_config, str)
                and _DIGEST.fullmatch(optical_config)
                and isinstance(optical_calibrations, (list, tuple))
                and len(optical_calibrations) > 0
            )
            provider_valid = (
                isinstance(provider_config, str)
                and _DIGEST.fullmatch(provider_config)
                and isinstance(provider_calibrations, (list, tuple))
                and len(provider_calibrations) > 0
            )
            if not (optical_valid or provider_valid):
                raise ValueError(
                    "admission requires either optical configuration/calibration "
                    "or a general provider configuration/calibration"
                )
        if kind is PresentationEventKind.PRESENTATION_REJECTED:
            admission = event.get("admission")
            if not isinstance(admission, Mapping) or admission.get("decision") not in {"REJECTED", "DEFERRED", "FALLBACK"}:
                raise ValueError("rejected event requires a non-admitted admission record")
        if kind is PresentationEventKind.COMPOSITOR_COMMITTED:
            physical = event.get("physical_effect")
            if not isinstance(physical, Mapping) or not physical.get("compositor_frame_id"):
                raise ValueError("compositor commit requires compositor frame identity")
            if not isinstance(event.get("optical_configuration_sha256"), str) or not _DIGEST.fullmatch(event["optical_configuration_sha256"]):
                raise ValueError("compositor commit requires optical configuration SHA-256")
            if not event.get("calibration_refs"):
                raise ValueError("compositor commit requires calibration references")
        if kind is PresentationEventKind.SCANOUT_RECEIPT:
            physical = event.get("physical_effect")
            if not isinstance(physical, Mapping):
                raise ValueError("scanout receipt requires physical_effect")
            if not physical.get("provider_receipt_ref") or isinstance(physical.get("scanout_sequence"), bool) or not isinstance(physical.get("scanout_sequence"), int):
                raise ValueError("scanout receipt requires provider receipt and scanout sequence")
            output_status = physical.get("output_status")
            if effect == "SCANNED_OUT" and output_status not in {"REPORTED", "PARTIAL"}:
                raise ValueError("SCANNED_OUT requires REPORTED or PARTIAL output status")
            if effect == "UNKNOWN" and output_status not in {"UNKNOWN", "NOT_PRESENTED"}:
                raise ValueError("UNKNOWN scanout requires UNKNOWN or NOT_PRESENTED output status")
        if kind is PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT:
            physical = event.get("physical_effect")
            if not isinstance(physical, Mapping):
                raise ValueError("nonvisual output receipt requires physical_effect")
            modality = physical.get("modality")
            if modality not in {"AUDIO", "HAPTIC", "CONVENTIONAL"}:
                raise ValueError("nonvisual output receipt requires AUDIO, HAPTIC or CONVENTIONAL modality")
            if not isinstance(physical.get("provider_receipt_ref"), str) or not physical["provider_receipt_ref"].strip():
                raise ValueError("nonvisual output receipt requires provider_receipt_ref")
            output_status = physical.get("output_status")
            if effect == "OUTPUT_REPORTED" and output_status not in {"REPORTED", "PARTIAL"}:
                raise ValueError("OUTPUT_REPORTED requires REPORTED or PARTIAL output status")
            if effect == "UNKNOWN" and output_status != "UNKNOWN":
                raise ValueError("UNKNOWN nonvisual receipt requires UNKNOWN output status")
        if kind is PresentationEventKind.SUBSEQUENT_RESPONSE and not event.get("response_refs"):
            raise ValueError("subsequent response requires observation/evidence references")
        if kind is PresentationEventKind.OUTCOME_ASSESSMENT:
            outcome = event.get("task_outcome")
            if not isinstance(outcome, Mapping) or outcome.get("status") not in {"SUCCESS", "PARTIAL", "FAILED", "UNKNOWN"}:
                raise ValueError("outcome assessment requires a declared task outcome")

        return kind, str(sequence)

    def append(self, event: Mapping[str, Any]) -> LedgerAppendResult:
        kind, sequence_text = self._validate_shape(event)
        event_id = str(event["event_id"])
        # Canonical JSON gives idempotency a stable content identity.
        canonical = json.dumps(event, sort_keys=True, separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        producer = event["producer"]
        timing = event["event_time"]
        producer_key = (
            str(event["episode_id"]), str(producer["producer_id"]),
            str(timing["clock_id"]), str(timing["clock_epoch"]),
        )

        with self._lock:
            prior_digest = self._digests.get(event_id)
            if prior_digest is not None:
                if prior_digest != digest:
                    raise ValueError("event_id reused with different content")
                return LedgerAppendResult(False, event_id, digest, "identical event replay ignored")

            # A presentation plan has one immutable semantic proposal and one
            # terminal admission decision. A changed proposal/decision needs a
            # new plan/version, not an overwrite of the old causal history.
            plan_events = [
                existing for existing in self._events.values()
                if existing["episode_id"] == event["episode_id"]
                and existing["plan_id"] == event["plan_id"]
            ]
            if kind is PresentationEventKind.PRESENTATION_PROPOSED and any(
                existing["event_kind"] == PresentationEventKind.PRESENTATION_PROPOSED.value
                for existing in plan_events
            ):
                raise ValueError("plan already has a presentation proposal")
            if kind in {
                PresentationEventKind.PRESENTATION_ADMITTED,
                PresentationEventKind.PRESENTATION_REJECTED,
            } and any(
                existing["event_kind"] in {
                    PresentationEventKind.PRESENTATION_ADMITTED.value,
                    PresentationEventKind.PRESENTATION_REJECTED.value,
                }
                for existing in plan_events
            ):
                raise ValueError("plan already has a terminal admission decision")

            parent_events = []
            for parent_id in event["causal_parent_ids"]:
                parent = self._events.get(parent_id)
                if parent is not None:
                    for field in ("episode_id", "trace_id", "plan_id"):
                        if parent[field] != event[field]:
                            raise ValueError(f"causal parent {parent_id} has mismatched {field}")
                    parent_events.append(parent)

            parent_kinds = {parent["event_kind"] for parent in parent_events}

            # Enforce that the physical provider output matches the modality
            # requested in the immutable semantic proposal.
            if kind in {
                PresentationEventKind.SCANOUT_RECEIPT,
                PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT,
            }:
                admission_parent = next(
                    (
                        parent for parent in parent_events
                        if parent["event_kind"] == PresentationEventKind.PRESENTATION_ADMITTED.value
                    ),
                    None,
                )
                if admission_parent is not None:
                    proposal = next(
                        (
                            self._events[parent_id]
                            for parent_id in admission_parent["causal_parent_ids"]
                            if parent_id in self._events
                            and self._events[parent_id]["event_kind"] == PresentationEventKind.PRESENTATION_PROPOSED.value
                        ),
                        None,
                    )
                    requested_modality = (
                        proposal.get("semantic_action", {}).get("modality")
                        if proposal is not None else None
                    )
                    actual_modality = (
                        "VISUAL"
                        if kind is PresentationEventKind.SCANOUT_RECEIPT
                        else event.get("physical_effect", {}).get("modality")
                    )
                    if requested_modality != actual_modality:
                        raise ValueError("physical output modality does not match admitted semantic request")

            required_parent = {
                PresentationEventKind.PRESENTATION_ADMITTED: {PresentationEventKind.PRESENTATION_PROPOSED.value},
                PresentationEventKind.PRESENTATION_REJECTED: {PresentationEventKind.PRESENTATION_PROPOSED.value},
                PresentationEventKind.COMPOSITOR_COMMITTED: {PresentationEventKind.PRESENTATION_ADMITTED.value},
                PresentationEventKind.SCANOUT_RECEIPT: {PresentationEventKind.COMPOSITOR_COMMITTED.value},
                PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT: {PresentationEventKind.PRESENTATION_ADMITTED.value},
                PresentationEventKind.OPTICAL_MEASUREMENT: {PresentationEventKind.SCANOUT_RECEIPT.value},
                PresentationEventKind.SUBSEQUENT_RESPONSE: {
                    PresentationEventKind.PRESENTATION_PROPOSED.value,
                    PresentationEventKind.PRESENTATION_REJECTED.value,
                    PresentationEventKind.SCANOUT_RECEIPT.value,
                    PresentationEventKind.OPTICAL_MEASUREMENT.value,
                    PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT.value,
                },
                PresentationEventKind.OUTCOME_ASSESSMENT: {
                    PresentationEventKind.SUBSEQUENT_RESPONSE.value,
                    PresentationEventKind.OPTICAL_MEASUREMENT.value,
                },
            }.get(kind)
            if required_parent is not None and not (parent_kinds & required_parent):
                raise ValueError(f"{kind.value} missing required causal presentation parent")
            if kind in {
                PresentationEventKind.COMPOSITOR_COMMITTED,
                PresentationEventKind.SCANOUT_RECEIPT,
                PresentationEventKind.NONVISUAL_OUTPUT_RECEIPT,
                PresentationEventKind.OPTICAL_MEASUREMENT,
            } and PresentationEventKind.PRESENTATION_REJECTED.value in parent_kinds:
                raise ValueError("rejected presentation cannot proceed to physical output")

            last_sequence = self._producer_sequences.get(producer_key)
            sequence = int(sequence_text)
            if last_sequence is not None and sequence <= last_sequence:
                raise ValueError("producer sequence must increase within a clock epoch")

            frozen = json.loads(canonical)
            self._events[event_id] = frozen
            self._digests[event_id] = digest
            self._producer_sequences[producer_key] = sequence
            return LedgerAppendResult(True, event_id, digest, "event appended")

    def get(self, event_id: str) -> dict[str, Any] | None:
        with self._lock:
            event = self._events.get(event_id)
            return json.loads(json.dumps(event)) if event is not None else None

    def events_for_plan(self, episode_id: str, plan_id: str) -> tuple[dict[str, Any], ...]:
        # Dict insertion order is the ledger append order. Do not sort by
        # timestamps from incomparable source clocks or by producer identity.
        with self._lock:
            selected = [
                event for event in self._events.values()
                if event["episode_id"] == episode_id and event["plan_id"] == plan_id
            ]
            return tuple(json.loads(json.dumps(event)) for event in selected)

    @property
    def count(self) -> int:
        with self._lock:
            return len(self._events)


__all__ = [
    "PresentationEventKind",
    "LedgerAppendResult",
    "PresentationLifecycleLedger",
]
