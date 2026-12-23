"""Synthetic intent-to-command handoff; does not authorize or execute the request."""
from __future__ import annotations

import json

from oranthra.intent_command_bridge import IntentCommandBridge, OperationBinding
from oranthra.intent_runtime import (
    EvidenceQuality,
    EvidenceRole,
    IntentArbiter,
    IntentEvidence,
    IntentPolicy,
)
from oranthra.os_layer import CommandRisk


def main() -> None:
    now_ns = 1_000_000_000
    evidence = [
        IntentEvidence(
            evidence_id="voice-1", event_id="event-voice-1", source_id="mic-1",
            channel="voice", candidate_id="candidate-1", role=EvidenceRole.COMMAND,
            observed_at_ns=900_000_000, timestamp_uncertainty_ns=2_000_000,
            valid_for_ns=500_000_000, quality=EvidenceQuality.VALID, confidence=0.92,
            provenance_ref="trace:voice-1", action="document.open",
        ),
        IntentEvidence(
            evidence_id="gaze-1", event_id="event-gaze-1", source_id="eye-1",
            channel="gaze", candidate_id="candidate-1", role=EvidenceRole.TARGET,
            observed_at_ns=910_000_000, timestamp_uncertainty_ns=2_000_000,
            valid_for_ns=500_000_000, quality=EvidenceQuality.VALID, confidence=0.85,
            provenance_ref="trace:gaze-1", target_id="spatial:document:q4",
            frame_id="world:session-1", calibration_epoch="cal-4",
        ),
        IntentEvidence(
            evidence_id="gesture-1", event_id="event-gesture-1", source_id="emg-1",
            channel="gesture", candidate_id="candidate-1", role=EvidenceRole.ACTIVATION,
            observed_at_ns=925_000_000, timestamp_uncertainty_ns=3_000_000,
            valid_for_ns=500_000_000, quality=EvidenceQuality.VALID, confidence=0.88,
            provenance_ref="trace:gesture-1", is_direct_user_input=True,
        ),
    ]
    policy = IntentPolicy(
        required_roles=frozenset({EvidenceRole.COMMAND, EvidenceRole.TARGET, EvidenceRole.ACTIVATION}),
        max_temporal_skew_ns=250_000_000,
        max_evidence_age_ns=1_000_000_000,
        min_confidence_by_role={
            EvidenceRole.COMMAND: 0.70,
            EvidenceRole.TARGET: 0.60,
            EvidenceRole.ACTIVATION: 0.75,
        },
        min_independent_channels=2,
    )
    assessment = IntentArbiter.assess(evidence, now_ns=now_ns, policy=policy)
    bridge = IntentCommandBridge({
        "document.open": OperationBinding(
            "document.open", "document.open", CommandRisk.LOW, requires_target=True
        )
    })
    result = bridge.prepare(
        assessment, evidence, evidence_policy=policy,
        principal_id="demo-user", target_device_id="local-desktop",
        request_id="request-1", idempotency_key="idempotency-1",
        parameters={"presentation": "user-selected"},
        now_ns=now_ns, request_ttl_ns=100_000_000, local_only=True,
    )
    print(json.dumps({
        "assessment": assessment.to_dict(),
        "build_status": result.status.value,
        "build_reason": result.reason,
        "command_request": ({
            "request_id": result.request.request_id,
            "operation": result.request.operation,
            "required_capability": result.request.required_capability,
            "risk": int(result.request.risk),
            "target_device_id": result.request.target_device_id,
            "parameters": dict(result.request.parameters),
            "evidence_refs": result.request.evidence_refs,
            "created_at_ns": result.request.created_at_ns,
            "expires_at_ns": result.request.expires_at_ns,
            "local_only": result.request.local_only,
        } if result.request else None),
        "note": "No provider was called; the existing OS authority gate must still evaluate this request."
    }, indent=2))


if __name__ == "__main__":
    main()
