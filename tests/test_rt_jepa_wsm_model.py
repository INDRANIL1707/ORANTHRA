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


def test_full_target_fusion_stack_starts_as_frozen_ema_copy():
    model=RTJEPAWSM(config())
    for name in model.modalities:
        pairs = (
            (model.context_encoders[name], model.target_encoders[name]),
            (model.quality_encoders[name], model.target_quality_encoders[name]),
            (model.time_encoders[name], model.target_time_encoders[name]),
            (model.attention_scores[name], model.target_attention_scores[name]),
        )
        for online_module, target_module in pairs:
            for online, target in zip(online_module.parameters(), target_module.parameters()):
                assert torch.equal(online, target)
                assert target.requires_grad is False
    assert torch.equal(model.fusion_query, model.target_fusion_query)
    assert torch.equal(model.missing_observation, model.target_missing_observation)
    assert model.target_fusion_query.requires_grad is False
    assert model.target_missing_observation.requires_grad is False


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
    assert torch.isfinite(output.total_loss)
    assert torch.isfinite(output.scale_nll)
    assert output.valid_target_count > 0
    output.total_loss.backward()
    assert any(p.grad is not None for p in model.context_encoders.parameters())
    assert any(p.grad is not None and torch.any(p.grad != 0) for p in model.scale_head.parameters())
    target_parameters = (
        list(model.target_encoders.parameters())
        + list(model.target_quality_encoders.parameters())
        + list(model.target_time_encoders.parameters())
        + list(model.target_attention_scores.parameters())
    )
    assert all(p.grad is None for p in target_parameters)
    assert model.target_fusion_query.grad is None
    assert model.target_missing_observation.grad is None
    model.update_target_encoders()


def test_target_ema_updates_the_complete_fusion_stack():
    model = RTJEPAWSM(config())
    online = model.quality_encoders["vision"].weight
    target = model.target_quality_encoders["vision"].weight
    before = target.detach().clone()
    before_query = model.target_fusion_query.detach().clone()
    with torch.no_grad():
        online.add_(1.0)
        model.fusion_query.add_(0.5)
    expected = before * (1.0 - model.config.ema_tau) + online * model.config.ema_tau
    expected_query = (
        before_query * (1.0 - model.config.ema_tau)
        + model.fusion_query * model.config.ema_tau
    )
    model.update_target_encoders()
    assert torch.allclose(target, expected)
    assert torch.allclose(model.target_fusion_query, expected_query)


def test_invalid_future_target_samples_are_excluded_from_loss():
    batch = make_synthetic_spatial_batch(
        episodes=2, horizon=5, seed=29, max_horizons=2,
    )
    masks = {name: values.clone() for name, values in batch.valid_masks.items()}
    for values in masks.values():
        values[0, 1:] = False
        values[1, :] = True
    model = RTJEPAWSM(config())
    inputs = batch.agent_inputs()
    inputs["valid_masks"] = masks
    result = model.training_loss(**inputs)
    # T=5, H=2 => 3 start positions x 2 horizons; only sample 1 is valid.
    assert result.valid_target_count == 6


def test_training_rejects_sequences_with_no_valid_future_targets():
    batch = make_synthetic_spatial_batch(
        episodes=2, horizon=5, seed=30, max_horizons=2,
    )
    masks = {name: values.clone() for name, values in batch.valid_masks.items()}
    for values in masks.values():
        values[:, 1:] = False
    inputs = batch.agent_inputs()
    inputs["valid_masks"] = masks
    model = RTJEPAWSM(config())
    with pytest.raises(ValueError, match="no valid future target"):
        model.training_loss(**inputs)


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
    assert model.model_contract["architecture_version"] == "0.3.0"
    assert model.model_contract["prediction_is_canonical_state"] is False


def test_candidate_and_executed_action_dimensions_can_differ():
    batch = make_synthetic_spatial_batch(
        episodes=3, horizon=6, seed=41, max_horizons=2,
    )
    cfg = RTJEPAWSMConfig(
        modality_dims={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2},
        action_dim=2,
        executed_action_dim=61,
        candidate_action_dim=32,
        quality_dim=4,
        time_feature_dim=2,
        latent_dim=16,
        memory_dim=24,
        width=32,
        max_horizons=2,
        observation_classes=4,
        successor_state_classes=4,
        ema_tau=0.2,
    )
    model = RTJEPAWSM(cfg)
    past_effects = torch.zeros(3, 6, 61)
    candidate_requests = torch.zeros(3, 2, 32)
    forecasts = model.predict(
        batch.modalities,
        batch.valid_masks,
        batch.quality_features,
        batch.time_features,
        past_effects,
        candidate_requests,
    )
    assert len(forecasts) == 2
    assert model.model_contract["executed_action_dim"] == 61
    assert model.model_contract["candidate_action_dim"] == 32
    candidate_probe = sum(f.predicted_latent.square().mean() for f in forecasts)
    candidate_probe.backward()
    assert any(
        parameter.grad is not None and torch.any(parameter.grad != 0)
        for parameter in model.candidate_action_gru.parameters()
    )
    assert all(parameter.grad is None for parameter in model.executed_action_gru.parameters())
    model.zero_grad(set_to_none=True)

    training_inputs = batch.agent_inputs()
    training_inputs["past_actions"] = past_effects
    training_inputs["executed_actions"] = torch.zeros(3, 5, 61)
    result = model.training_loss(**training_inputs)
    assert torch.isfinite(result.total_loss)
    result.total_loss.backward()
    assert any(
        parameter.grad is not None and torch.any(parameter.grad != 0)
        for parameter in model.executed_action_gru.parameters()
    )
    assert all(parameter.grad is None for parameter in model.candidate_action_gru.parameters())


def test_legacy_shared_action_dim_remains_compatible():
    cfg = config()
    model = RTJEPAWSM(cfg)
    assert cfg.effective_executed_action_dim == cfg.action_dim
    assert cfg.effective_candidate_action_dim == cfg.action_dim
    assert model.model_contract["executed_action_dim"] == cfg.action_dim
    assert model.model_contract["candidate_action_dim"] == cfg.action_dim
