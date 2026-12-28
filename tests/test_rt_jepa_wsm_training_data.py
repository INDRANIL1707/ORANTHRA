from __future__ import annotations
import pytest

torch=pytest.importorskip("torch")
from synthetic_spatial import (
    EpisodeSplit,audit_disjoint_splits,make_synthetic_spatial_batch,
)


def test_synthetic_dataset_is_reproducible_and_marked_synthetic_only():
    a=make_synthetic_spatial_batch(episodes=3,horizon=5,seed=77,max_horizons=2)
    b=make_synthetic_spatial_batch(episodes=3,horizon=5,seed=77,max_horizons=2)
    assert torch.equal(a.modalities["vision"],b.modalities["vision"])
    assert a.metadata["evidence_class"]=="SYNTHETIC_MODEL_ONLY"
    assert "neural" not in a.modalities


def test_evaluator_truth_is_not_returned_to_model_inputs():
    batch=make_synthetic_spatial_batch(episodes=2,horizon=5,seed=78,max_horizons=2)
    inputs=batch.agent_inputs()
    assert "evaluator_truth" not in inputs
    assert "modalities" in inputs


def test_episode_and_world_configuration_leakage_is_rejected():
    a=EpisodeSplit("train",("e1","e2"),("world1","world2"))
    b=EpisodeSplit("test",("e3",),("world3",))
    audit_disjoint_splits((a,b))
    leaked=EpisodeSplit("test",("e3",),("world2",))
    with pytest.raises(ValueError,match="leakage"):
        audit_disjoint_splits((a,leaked))
