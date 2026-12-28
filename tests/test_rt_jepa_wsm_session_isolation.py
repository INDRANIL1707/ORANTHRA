from __future__ import annotations

import pytest
torch = pytest.importorskip("torch")

from dataclasses import replace

from oranthra.rt_jepa_wsm.contracts import Modality, ObservationKind, ObservationPacket, QualityValue
from oranthra.rt_jepa_wsm.streaming import StreamWindowAssembler


DIMS = {"vision": 2, "gaze": 2}
SCHEMAS = {name: f"{name}.features.v1" for name in DIMS}
MODALITIES = {"vision": Modality.VISION, "gaze": Modality.GAZE}


def packet(name: str, episode: str, values: tuple[float, float], *, seq: int = 1, time_ns: int = 100):
    return ObservationPacket(
        event_id=f"event:{episode}:{name}:{seq}",
        episode_id=episode,
        stream_id=f"stream:{episode}:{name}",
        source_id=f"device:{episode}:{name}",
        sequence=seq,
        modality=MODALITIES[name],
        source_clock_domain=f"{episode}:{name}:clock",
        source_epoch="epoch-1",
        event_time_ns=time_ns,
        timestamp_uncertainty_ns=1,
        arrival_time_ns=time_ns + 2,
        observation_kind=ObservationKind.MEASURED,
        feature_schema_id=SCHEMAS[name],
        feature_values=values,
        feature_mask=(True, True),
        quality_metrics=(QualityValue("valid_fraction", 1.0, "ratio"),),
        calibration_ref=f"cal:{episode}:{name}",
        provenance_ref=f"prov:{episode}:{name}",
        payload_ref=f"protected:{episode}:{name}",
    )


def make_assembler():
    return StreamWindowAssembler(
        DIMS,
        SCHEMAS,
        max_modality_age_ns=100_000_000,
        max_cross_modal_skew_ns=10_000_000,
    )


def test_feature_assembly_is_isolated_by_episode():
    assembler = make_assembler()
    a = packet("vision", "session-a", (1.0, 0.0))
    b = packet("vision", "session-b", (0.0, 1.0))
    assert assembler.ingest(a)
    assert assembler.ingest(b)

    frame_a = assembler.assemble(as_of_ns=110, episode_id="session-a")
    frame_b = assembler.assemble(as_of_ns=110, episode_id="session-b")

    assert frame_a is not None and frame_b is not None
    assert frame_a.episode_id == "session-a"
    assert frame_b.episode_id == "session-b"
    assert frame_a.modalities["vision"].flatten().tolist() == [1.0, 0.0]
    assert frame_b.modalities["vision"].flatten().tolist() == [0.0, 1.0]
    assert frame_a.event_ids == (a.event_id,)
    assert frame_b.event_ids == (b.event_id,)
    assert not frame_a.valid_masks["gaze"].any()
    assert not frame_b.valid_masks["gaze"].any()


def test_implicit_episode_selection_refuses_ambiguous_multi_session_state():
    assembler = make_assembler()
    assembler.ingest(packet("vision", "session-a", (1.0, 0.0)))
    assembler.ingest(packet("vision", "session-b", (0.0, 1.0)))
    with pytest.raises(ValueError, match="episode_id is required"):
        assembler.assemble(as_of_ns=110)


def test_episode_reset_does_not_clear_another_session():
    assembler = make_assembler()
    assembler.ingest(packet("vision", "session-a", (1.0, 0.0)))
    assembler.ingest(packet("vision", "session-b", (0.0, 1.0)))
    assembler.reset("session-a")

    assert assembler.assemble(as_of_ns=110, episode_id="session-a") is None
    frame_b = assembler.assemble(as_of_ns=110, episode_id="session-b")
    assert frame_b is not None
    assert frame_b.event_ids == ("event:session-b:vision:1",)
