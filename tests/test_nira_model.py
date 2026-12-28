import pytest

torch = pytest.importorskip("torch")

from training.nira.model import NIRAConfig, NIRAWindowModel, compute_nira_loss


def make_config():
    return NIRAConfig(
        modality="eeg",
        channel_names=("C3", "Cz", "C4"),
        sampling_rate_hz=250,
        bandpass_hz=(0.5, 40.0),
        preprocessing_ref="test-preprocessing-v1",
        class_names=("NO_CONTROL", "left", "right"),
        observed_class_ids=(0, 1, 2),
        quality_feature_names=(
            "finite_sample_fraction", "artifact_proxy_fraction",
            "quality_proxy_3", "quality_proxy_4",
        ),
        quality_dim=4,
        hidden_dim=16,
        kernel_size=5,
        dilations=(1, 2, 4),
        dropout=0.0,
    )


def make_inputs(batch=2, channels=3, steps=48):
    return {
        "signal": torch.randn(batch, channels, steps),
        "channel_mask": torch.ones(batch, channels, dtype=torch.bool),
        "sample_mask": torch.ones(batch, steps, dtype=torch.bool),
        "quality": torch.rand(batch, 4),
    }


def test_nira_emits_task_and_abstention_heads():
    model = NIRAWindowModel(make_config()).eval()
    output = model(**make_inputs())
    assert output.class_logits.shape == (2, 3)
    assert output.abstain_logits.shape == (2,)
    assert output.embedding.shape == (2, 16)
    assert output.valid_window.tolist() == [True, True]


def test_nira_rejects_empty_channel_or_sample_windows():
    model = NIRAWindowModel(make_config()).eval()
    inputs = make_inputs(batch=2)
    inputs["channel_mask"][0].fill_(False)
    inputs["sample_mask"][1].fill_(False)
    output = model(**inputs)
    assert output.valid_window.tolist() == [False, False]


def test_nira_temporal_encoder_is_causal_within_a_completed_window():
    model = NIRAWindowModel(make_config()).eval()
    full = make_inputs(batch=1, steps=40)
    prefix_steps = 17
    full_features, _ = model.encode_temporal(**full)
    prefix_features, _ = model.encode_temporal(
        signal=full["signal"][:, :, :prefix_steps],
        channel_mask=full["channel_mask"],
        sample_mask=full["sample_mask"][:, :prefix_steps],
        quality=full["quality"],
    )
    assert torch.allclose(
        full_features[:, :, :prefix_steps],
        prefix_features,
        atol=1e-6,
    )


def test_nira_masked_multitask_loss_backpropagates():
    model = NIRAWindowModel(make_config())
    output = model(**make_inputs())
    labels = torch.tensor([1, -1])
    abstain = torch.tensor([0, 1])
    losses = compute_nira_loss(output, labels, abstain)
    assert all(torch.isfinite(value) for value in losses.values())
    losses["total"].backward()
    assert any(parameter.grad is not None for parameter in model.parameters())


def test_nira_config_requires_exact_modality_and_null_class():
    with pytest.raises(ValueError, match="class_names"):
        NIRAConfig(
            modality="eeg",
            channel_names=("C3",),
            sampling_rate_hz=250,
            bandpass_hz=(0.5, 40.0),
            preprocessing_ref="test",
            class_names=("left", "right"),
            observed_class_ids=(0, 1),
            quality_feature_names=(
                "q0", "q1", "q2", "q3"
            ),
        )


def test_missing_sample_value_cannot_leak_into_nira_temporal_features():
    model = NIRAWindowModel(make_config()).eval()
    inputs = make_inputs(batch=1, steps=48)
    inputs["sample_mask"][:, 10] = False
    first, _ = model.encode_temporal(**inputs)
    inputs["signal"][:, :, 10] = 1_000_000.0
    second, _ = model.encode_temporal(**inputs)
    assert torch.allclose(first, second, atol=1e-6)


def test_sample_mask_is_an_explicit_temporal_signal_not_just_zero_fill():
    model = NIRAWindowModel(make_config()).eval()
    inputs = make_inputs(batch=1, steps=48)
    inputs["signal"][:, :, 10] = 0.0
    valid, _ = model.encode_temporal(**inputs)
    inputs["sample_mask"][:, 10] = False
    missing, _ = model.encode_temporal(**inputs)
    assert not torch.allclose(valid[:, :, 10:], missing[:, :, 10:])


def test_nira_observed_class_mask_excludes_unobserved_no_control_class():
    config = NIRAConfig(
        modality="semg",
        channel_names=("EMG1", "EMG2"),
        sampling_rate_hz=512.0,
        bandpass_hz=(20.0, 210.0),
        preprocessing_ref="segmented-sem-windows-v1",
        class_names=("NO_CONTROL", "word-001", "word-002"),
        observed_class_ids=(1, 2),
        quality_feature_names=("q0", "q1", "q2", "q3"),
        interaction_evidence_eligible=False,
        hidden_dim=8,
        kernel_size=5,
        dilations=(1,),
        dropout=0.0,
    )
    model = NIRAWindowModel(config).eval()
    inputs = {
        "signal": torch.randn(1, 2, 128),
        "channel_mask": torch.ones(1, 2, dtype=torch.bool),
        "sample_mask": torch.ones(1, 128, dtype=torch.bool),
        "quality": torch.rand(1, 4),
    }
    output = model(**inputs)
    assert output.observed_class_mask.tolist() == [False, True, True]
    assert output.class_logits[0, 0].item() == torch.finfo(output.class_logits.dtype).min
    assert int(output.class_logits.argmax(-1).item()) in (1, 2)


def test_nira_loss_rejects_label_for_class_without_observed_support():
    config = NIRAConfig(
        modality="semg",
        channel_names=("EMG1",),
        sampling_rate_hz=512.0,
        bandpass_hz=(20.0, 210.0),
        preprocessing_ref="segmented-sem-windows-v1",
        class_names=("NO_CONTROL", "word-001"),
        observed_class_ids=(1,),
        quality_feature_names=("q0", "q1", "q2", "q3"),
        hidden_dim=8,
        kernel_size=5,
        dilations=(1,),
    )
    model = NIRAWindowModel(config)
    inputs = {
        "signal": torch.randn(1, 1, 64),
        "channel_mask": torch.ones(1, 1, dtype=torch.bool),
        "sample_mask": torch.ones(1, 64, dtype=torch.bool),
        "quality": torch.rand(1, 4),
    }
    output = model(**inputs)
    with pytest.raises(ValueError, match="observed class support"):
        compute_nira_loss(
            output,
            torch.tensor([0]),
            torch.tensor([-1]),
        )


def test_nira_config_rejects_duplicate_or_invalid_observed_class_ids():
    with pytest.raises(ValueError, match="observed_class_ids"):
        NIRAConfig(
            modality="eeg",
            channel_names=("Cz",),
            sampling_rate_hz=250,
            bandpass_hz=(0.5, 40),
            preprocessing_ref="test",
            class_names=("NO_CONTROL", "left"),
            observed_class_ids=(1, 1),
            quality_feature_names=("q0", "q1", "q2", "q3"),
        )
    with pytest.raises(ValueError, match="observed_class_ids"):
        NIRAConfig(
            modality="eeg",
            channel_names=("Cz",),
            sampling_rate_hz=250,
            bandpass_hz=(0.5, 40),
            preprocessing_ref="test",
            class_names=("NO_CONTROL", "left"),
            observed_class_ids=(2,),
            quality_feature_names=("q0", "q1", "q2", "q3"),
        )


def test_nira_config_cannot_be_interaction_eligible_without_observed_no_control():
    with pytest.raises(ValueError, match="must observe NO_CONTROL"):
        NIRAConfig(
            modality="semg",
            channel_names=("EMG1",),
            sampling_rate_hz=512,
            bandpass_hz=(20, 210),
            preprocessing_ref="target-only-v1",
            class_names=("NO_CONTROL", "word-001"),
            observed_class_ids=(1,),
            quality_feature_names=("q0", "q1", "q2", "q3"),
            interaction_evidence_eligible=True,
        )
