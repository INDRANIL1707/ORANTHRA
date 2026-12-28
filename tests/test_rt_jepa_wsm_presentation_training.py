from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from synthetic_presentation import make_synthetic_presentation_batch
from oranthra.rt_jepa_wsm.model import RTJEPAWSM, RTJEPAWSMConfig


def test_presentation_interaction_dataset_is_reproducible_and_synthetic_only():
    a = make_synthetic_presentation_batch(
        episodes=3, horizon=8, seed=712, max_horizons=3,
    )
    b = make_synthetic_presentation_batch(
        episodes=3, horizon=8, seed=712, max_horizons=3,
    )
    assert torch.equal(a.modalities["gaze"], b.modalities["gaze"])
    assert torch.equal(a.executed_actions, b.executed_actions)
    assert a.metadata["evidence_class"] == "SYNTHETIC_MODEL_ONLY"
    assert a.metadata["optical_measurement_available"] is False
    assert a.metadata["human_participant_data_used"] is False
    assert a.metadata["neural_data_used"] is False


def test_training_inputs_exclude_evaluator_truth_and_candidate_rollouts():
    batch = make_synthetic_presentation_batch(
        episodes=3, horizon=8, seed=713, max_horizons=3,
    )
    inputs = batch.agent_inputs()
    assert "evaluator_truth" not in inputs
    assert "candidate_rollouts" not in inputs
    assert batch.evaluator_truth.shape == (3, 9, 8)
    assert batch.past_actions.shape == (3, 9, 62)
    assert batch.executed_actions.shape == (3, 8, 62)
    assert batch.candidate_rollouts["visual_world_foveal"].shape == (3, 3, 32)


def test_typed_presentation_batch_trains_and_predicts_with_distinct_action_paths():
    batch = make_synthetic_presentation_batch(
        episodes=4, horizon=9, seed=714, max_horizons=3,
    )
    config = RTJEPAWSMConfig(
        modality_dims={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2},
        action_dim=2,
        executed_action_dim=62,
        candidate_action_dim=32,
        quality_dim=4,
        time_feature_dim=2,
        latent_dim=16,
        memory_dim=24,
        width=32,
        max_horizons=3,
        observation_classes=4,
        successor_state_classes=4,
        ema_tau=0.2,
    )
    model = RTJEPAWSM(config)
    result = model.training_loss(**batch.agent_inputs())
    assert torch.isfinite(result.total_loss)
    assert result.valid_target_count > 0

    predictions = model.predict(
        batch.modalities,
        batch.valid_masks,
        batch.quality_features,
        batch.time_features,
        batch.past_actions,
        batch.candidate_rollouts["visual_world_foveal"],
    )
    assert len(predictions) == 3
    assert all(item.predicted_latent.shape == (4, 16) for item in predictions)


def test_calibration_rejection_and_visual_scanout_have_distinct_effect_codes():
    batch = make_synthetic_presentation_batch(
        episodes=12, horizon=8, seed=715, max_horizons=2,
        invalid_calibration_probability=0.2,
        stale_calibration_probability=0.2,
    )
    # Output-state one-hot begins after 32 candidate features and four admission categories.
    output_start = 36
    output_codes = batch.executed_actions[:, :, output_start:output_start + 6]
    # The generator should expose both no-output and scanout dispositions.
    output_indices = output_codes.argmax(dim=-1)
    assert (output_indices == 0).any()  # NOT_PRESENTED
    assert (output_indices == 2).any()  # SCANNED_OUT
    assert (output_indices == 5).any()  # NONVISUAL_OUTPUT_REPORTED
    # Synthetic outputs never claim independent optical measurement.
    measurement_flag = batch.executed_actions[:, :, -1]
    assert torch.all(measurement_flag == 0)


def test_candidate_rollouts_use_last_observed_features_not_hidden_simulator_truth():
    batch = make_synthetic_presentation_batch(
        episodes=5, horizon=9, seed=716, max_horizons=3,
    )
    candidate = batch.candidate_rollouts["visual_world_foveal"][:, 0]
    observed = batch.modalities["vision"][:, -1, :2].clamp(-1.0, 1.0)
    assert torch.allclose(candidate[:, 28:30], observed, atol=1e-6, rtol=0.0)
