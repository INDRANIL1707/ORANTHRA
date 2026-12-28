from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from training.iipe.model import IIPEConfig, IIPEStreamModel, compute_iipe_loss


def make_inputs(batch=2, steps=5):
    return {
        "features": torch.randn(batch, steps, 7),
        "feature_mask": torch.ones(batch, steps, 7, dtype=torch.bool),
        "source_ids": torch.zeros(batch, steps, dtype=torch.long),
        "event_type_ids": torch.ones(batch, steps, dtype=torch.long),
        "role_ids": torch.zeros(batch, steps, dtype=torch.long),
        "quality": torch.rand(batch, steps, 5),
        "time_features": torch.rand(batch, steps, 3),
        "valid_mask": torch.ones(batch, steps, dtype=torch.bool),
    }


def make_model():
    return IIPEStreamModel(IIPEConfig(
        feature_dim=7,
        source_count=3,
        event_type_count=4,
        role_count=5,
        intent_count=6,
        target_count=4,
        state_count=5,
        hidden_dim=16,
        dropout=0.0,
    ))


def test_forward_emits_separate_intent_target_state_and_abstention_heads():
    model = make_model().eval()
    inputs = make_inputs()
    output = model(**inputs)
    assert output.intent_logits.shape == (2, 5, 6)
    assert output.target_logits.shape == (2, 5, 4)
    assert output.state_logits.shape == (2, 5, 5)
    assert output.abstain_logits.shape == (2, 5)
    assert output.valid_mask.shape == (2, 5)


def test_invalid_event_does_not_advance_streaming_state():
    model = make_model().eval()
    inputs = make_inputs(batch=1, steps=1)
    state = torch.randn(1, model.config.hidden_dim)
    inputs["valid_mask"].fill_(False)
    _, next_state = model.forward_step(
        inputs["features"][:, 0],
        inputs["feature_mask"][:, 0],
        inputs["source_ids"][:, 0],
        inputs["event_type_ids"][:, 0],
        inputs["role_ids"][:, 0],
        inputs["quality"][:, 0],
        inputs["time_features"][:, 0],
        inputs["valid_mask"][:, 0],
        state=state,
    )
    assert torch.equal(next_state, state)


def test_sequence_forward_matches_repeated_causal_step_in_eval_mode():
    model = make_model().eval()
    inputs = make_inputs(batch=1, steps=4)
    full = model(**inputs)
    state = model.initial_state(1, device=inputs["features"].device)
    outputs = []
    for t in range(4):
        heads, state = model.forward_step(
            inputs["features"][:, t],
            inputs["feature_mask"][:, t],
            inputs["source_ids"][:, t],
            inputs["event_type_ids"][:, t],
            inputs["role_ids"][:, t],
            inputs["quality"][:, t],
            inputs["time_features"][:, t],
            inputs["valid_mask"][:, t],
            state=state,
        )
        outputs.append(heads["intent_logits"])
    streamed = torch.stack(outputs, dim=1)
    assert torch.allclose(full.intent_logits, streamed, atol=1e-6)
    assert torch.allclose(full.final_state, state, atol=1e-6)


def test_masked_multitask_loss_backpropagates_and_ignores_missing_labels():
    model = make_model()
    inputs = make_inputs()
    output = model(**inputs)
    labels = {
        "intent": torch.tensor([[0, 1, -1, 2, 0], [0, 1, 2, -1, 0]]),
        "target": torch.tensor([[0, 1, -1, 2, 0], [0, -1, 2, 3, 0]]),
        "state": torch.tensor([[0, 1, 2, 3, 4], [0, 1, -1, 3, 4]]),
        "abstain": torch.tensor([[0, 0, -1, 1, 0], [0, 1, 0, -1, 0]]),
    }
    losses = compute_iipe_loss(output, labels)
    assert all(torch.isfinite(value) for value in losses.values())
    losses["total"].backward()
    assert any(parameter.grad is not None for parameter in model.parameters())


def test_all_unlabelled_targets_produce_zero_target_loss():
    model = make_model()
    inputs = make_inputs()
    output = model(**inputs)
    labels = {
        "intent": torch.full((2, 5), -1, dtype=torch.long),
        "target": torch.full((2, 5), -1, dtype=torch.long),
        "state": torch.full((2, 5), -1, dtype=torch.long),
        "abstain": torch.full((2, 5), -1, dtype=torch.long),
    }
    losses = compute_iipe_loss(output, labels)
    assert losses["total"].item() == 0.0


def test_masked_feature_values_do_not_influence_event_encoding():
    model = make_model().eval()
    inputs = make_inputs(batch=1, steps=1)
    inputs["feature_mask"][:, :, 1] = False
    first = model(**inputs).intent_logits
    inputs["features"][:, :, 1] = 1_000_000.0
    second = model(**inputs).intent_logits
    assert torch.allclose(first, second, atol=1e-6)
