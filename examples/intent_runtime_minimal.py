"""Synthetic walk through intent evidence assessment; no provider side effects."""
from __future__ import annotations

import json

from oranthra.intent_runtime import (
    EvidenceQuality,
    EvidenceRole,
    IntentArbiter,
    IntentEvidence,
    IntentPolicy,
)


def main() -> None:
    # These thresholds are demonstration values, not ORANTHRA product requirements.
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
    evidence = [
        IntentEvidence("voice-1", "event-v1", "microphone-1", "voice", "candidate-1",
                       EvidenceRole.COMMAND, 900_000_000, 2_000_000, 500_000_000,
                       EvidenceQuality.VALID, 0.92, "trace:voice-1", action="document.open"),
        IntentEvidence("gaze-1", "event-g1", "eye-tracker-1", "gaze", "candidate-1",
                       EvidenceRole.TARGET, 910_000_000, 2_000_000, 500_000_000,
                       EvidenceQuality.VALID, 0.85, "trace:gaze-1", target_id="spatial:document:q4",
                       frame_id="world:session-1", calibration_epoch="cal-4"),
        IntentEvidence("gesture-1", "event-h1", "emg-band-1", "gesture", "candidate-1",
                       EvidenceRole.ACTIVATION, 925_000_000, 3_000_000, 500_000_000,
                       EvidenceQuality.VALID, 0.88, "trace:gesture-1", is_direct_user_input=True),
    ]
    assessment = IntentArbiter.assess(evidence, now_ns=950_000_000, policy=policy)
    print(json.dumps(assessment.to_dict(), indent=2))
    print("This assessment is not a permit; CFR/authority and provider-side checks remain mandatory.")


if __name__ == "__main__":
    main()
