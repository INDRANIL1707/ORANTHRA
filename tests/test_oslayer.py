from __future__ import annotations

import pytest

from oranthra.oslayer import (
    Decision,
    Intent,
    Modality,
    Observation,
    ORANTHRAOSLayer,
    OSLayerConfig,
    SensorialBus,
)


def make_observation(
    observation_id: str,
    modality: Modality,
    *,
    captured_at_ns: int = 1_000,
    received_at_ns: int = 1_200,
    confidence: float = 0.9,
    source: str = "sensor://local",
    payload: dict[str, object] | None = None,
    frame: str | None = "world",
) -> Observation:
    return Observation(
        observation_id=observation_id,
        modality=modality,
        source=source,
        captured_at_ns=captured_at_ns,
        received_at_ns=received_at_ns,
        payload=payload or {"value": observation_id},
        confidence=confidence,
        frame=frame,
    )


def test_sensorial_bus_keeps_a_single_modality() -> None:
    bus = SensorialBus(modality=Modality.VOICE, capacity=2)
    first = make_observation("obs-1", Modality.VOICE)
    second = make_observation("obs-2", Modality.VOICE, captured_at_ns=2_000, received_at_ns=2_100)
    bus.publish(first)
    bus.publish(second)

    assert len(bus) == 2
    assert bus.latest() == second
    assert bus.snapshot() == (first, second)


def test_sensorial_bus_rejects_mismatched_modalities() -> None:
    bus = SensorialBus(modality=Modality.GAZE, capacity=1)
    with pytest.raises(ValueError, match="cannot accept"):
        bus.publish(make_observation("obs-x", Modality.VOICE))


def test_os_layer_compiles_intent_from_multiple_modalities() -> None:
    layer = ORANTHRAOSLayer(OSLayerConfig(bus_capacity=4))
    layer.ingest_observation(make_observation("voice-1", Modality.VOICE))
    layer.ingest_observation(make_observation("gaze-1", Modality.GAZE, confidence=0.8))
    layer.ingest_observation(make_observation("gesture-1", Modality.GESTURE, confidence=0.95))

    intent = layer.compile_intent(
        intent_id="intent-1",
        summary="Open the workspace map",
        objective="focus the workspace map",
        requested_action="open_panel",
        target="local:workspace-map",
        parameters={"panel": "map"},
    )

    assert intent.intent_id == "intent-1"
    assert intent.modalities == (Modality.VOICE, Modality.GAZE, Modality.GESTURE)
    assert set(intent.evidence_ids) == {"voice-1", "gaze-1", "gesture-1"}
    assert intent.confidence == pytest.approx((0.9 + 0.8 + 0.95) / 3, rel=1e-6)


def test_confirmation_gate_triggers_for_low_confidence_or_remote_target() -> None:
    layer = ORANTHRAOSLayer(OSLayerConfig(confirmation_threshold=0.9))
    layer.ingest_observation(make_observation("bci-1", Modality.BCI, confidence=0.7))

    intent = layer.compile_intent(
        intent_id="intent-2",
        summary="Send command to remote device",
        objective="dispatch command",
        requested_action="dispatch",
        target="remote:device-42",
    )
    decision = layer.decide(intent, allowed_capabilities=("remote.dispatch",))

    assert decision.decision is Decision.REQUIRE_CONFIRMATION
    assert decision.confirmation_required is True
    assert "confidence" in decision.reason or "remote target" in decision.reason or "high-risk modality" in decision.reason


def test_receipt_records_final_route_and_status() -> None:
    layer = ORANTHRAOSLayer()
    layer.ingest_observation(make_observation("voice-2", Modality.VOICE))
    intent = layer.compile_intent(
        intent_id="intent-3",
        summary="Toggle a local pane",
        objective="toggle pane",
        requested_action="toggle",
        target="local:pane",
    )
    decision = layer.decide(intent, allowed_capabilities=("ui.toggle",))
    receipt = layer.emit_receipt(intent, decision, routed_to="ui://pane", created_at_ns=9_999)

    assert receipt.intent_id == "intent-3"
    assert receipt.routed_to == "ui://pane"
    assert receipt.status == decision.decision.value
    assert receipt.evidence_ids == ("voice-2",)


def test_observation_requires_consistent_timestamps() -> None:
    with pytest.raises(ValueError, match="received_at_ns must be greater than or equal"):
        make_observation("bad", Modality.SYSTEM, captured_at_ns=2_000, received_at_ns=1_000)
