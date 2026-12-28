from __future__ import annotations
import pytest
torch=pytest.importorskip("torch")

from oranthra.rt_jepa_wsm.model import RTJEPAWSM, RTJEPAWSMConfig
from synthetic_spatial import make_synthetic_spatial_batch


def config():
    return RTJEPAWSMConfig(
        modality_dims={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2},
        action_dim=2,quality_dim=4,time_feature_dim=2,latent_dim=16,
        memory_dim=24,width=32,max_horizons=2,
        observation_classes=4,successor_state_classes=4,ema_tau=0.2,
    )


def test_target_encoders_start_as_frozen_copies():
    model=RTJEPAWSM(config())
    for name in model.modalities:
        for online,target in zip(model.context_encoders[name].parameters(),
                                 model.target_encoders[name].parameters()):
            assert torch.equal(online,target)
            assert target.requires_grad is False


def test_predict_returns_multiple_horizons_and_joint_laws():
    batch=make_synthetic_spatial_batch(
        episodes=3,horizon=6,seed=11,max_horizons=2,
    )
    model=RTJEPAWSM(config()).eval()
    forecasts=model.predict(
        batch.modalities,batch.valid_masks,batch.quality_features,batch.time_features,
        batch.past_actions,torch.zeros(3,2,2),
    )
    assert len(forecasts)==2
    for forecast in forecasts:
        assert forecast.predicted_latent.shape==(3,16)
        assert forecast.latent_scale.shape==(3,16)
        assert forecast.joint_logits.shape==(3,4,4)
        assert torch.allclose(forecast.joint_probabilities().sum((-1,-2)),torch.ones(3),atol=1e-6)


def test_training_loss_is_causal_target_and_backpropagates():
    batch=make_synthetic_spatial_batch(
        episodes=3,horizon=6,seed=12,max_horizons=2,
    )
    model=RTJEPAWSM(config())
    output=model.training_loss(**batch.agent_inputs())
    assert output.total_loss.item()>=0
    output.total_loss.backward()
    assert any(p.grad is not None for p in model.context_encoders.parameters())
    assert all(p.grad is None for p in model.target_encoders.parameters())
    model.update_target_encoders()


def test_all_missing_modalities_use_missing_observation_token():
    batch=make_synthetic_spatial_batch(
        episodes=2,horizon=4,seed=13,max_horizons=2,
    )
    masks={k:torch.zeros_like(v) for k,v in batch.valid_masks.items()}
    model=RTJEPAWSM(config())
    fused,observed=model.fuse_modalities(
        batch.modalities,masks,batch.quality_features,batch.time_features,
    )
    assert observed.sum().item()==0
    assert torch.isfinite(fused).all()


def test_surrogate_input_dimensions_are_explicit_and_not_a_vjepa_claim():
    model=RTJEPAWSM(config())
    assert model.model_contract["architecture_id"]=="rt-jepa-wsm-multimodal-reference"
    assert model.model_contract["prediction_is_canonical_state"] is False
