from __future__ import annotations

import numpy as np
import pytest

from training.nira.prepare_nemar_semg import (
    EXPECTED_CHANNELS,
    PREPROCESSING_REF,
    prepare_session_windows,
)


def synthetic_volts():
    samples = 2048 * 100
    time = np.arange(samples, dtype=np.float64) / 512.0
    signal_uV = np.vstack([
        50.0 * np.sin(2 * np.pi * (25 + channel * 5) * time)
        for channel in range(6)
    ])
    return signal_uV / 1_000_000.0


def synthetic_events():
    return [
        {
            "onset": f"{index * 4:.4f}",
            "duration": "4.0000",
            "trial_type": f"word_{index + 1:03d}_word{index + 1}",
            "word_index": str(index + 1),
            "english_word": f"Word{index + 1}",
            "korean_word": f"한글{index + 1}",
        }
        for index in range(100)
    ]


def prepare(
    signal=None, events=None, *, rate=512.0, names=EXPECTED_CHANNELS,
    statuses=("good",) * 6,
):
    return prepare_session_windows(
        synthetic_volts() if signal is None else signal,
        channel_names=names,
        channel_status=statuses,
        channel_units=("uV",) * 6,
        sampling_rate_hz=rate,
        event_rows=synthetic_events() if events is None else events,
        participant_id="sub-01",
        session_label="ses-01",
        recording_ref="sub-01/ses-01/emg/example.bdf",
    )


def test_semg_session_conversion_preserves_exact_four_second_source_trials_and_units():
    result = prepare()
    assert result["signal"].shape == (100, 6, 2048)
    assert result["signal"].dtype == np.float32
    assert result["signal"][0, 0, 128] == pytest.approx(
        synthetic_volts()[0, 128] * 1_000_000,
        rel=1e-5,
        abs=1e-4,
    )
    assert result["window_start_sample"].tolist() == [
        index * 2048 for index in range(100)
    ]
    assert result["window_end_sample"].tolist() == [
        (index + 1) * 2048 for index in range(100)
    ]
    assert result["class_labels"].tolist() == list(range(1, 101))
    assert result["abstain_labels"].tolist() == [-1] * 100
    assert result["channel_mask"].all()
    assert result["sample_mask"].all()
    assert result["filtering_applied"] is False
    assert result["resampling_applied"] is False
    assert result["unit"] == "uV"
    assert result["window_id"][0] == "nm001437:sub-01:ses-01:word_001"
    assert PREPROCESSING_REF.startswith("nemar.nm001437.v1.0.0")


def test_semg_conversion_refuses_order_mismatch_or_bad_units():
    with pytest.raises(ValueError, match="ordered source channel"):
        prepare(names=tuple(reversed(EXPECTED_CHANNELS)))
    with pytest.raises(ValueError, match="microvolt"):
        prepare_session_windows(
            synthetic_volts(),
            channel_names=EXPECTED_CHANNELS,
            channel_status=("good",) * 6,
            channel_units=("V",) * 6,
            sampling_rate_hz=512.0,
            event_rows=synthetic_events(),
            participant_id="sub-01",
            session_label="ses-01",
            recording_ref="test.bdf",
        )


def test_semg_conversion_refuses_resampling_or_wrong_window_grid():
    with pytest.raises(ValueError, match="512 Hz"):
        prepare(rate=2048.0)
    events = synthetic_events()
    events[20] = {**events[20], "onset": "81.0"}
    with pytest.raises(ValueError, match="onset"):
        prepare(events=events)


def test_semg_conversion_refuses_missing_trials_and_nonfinite_signal():
    with pytest.raises(ValueError, match="exactly 100"):
        prepare(events=synthetic_events()[:-1])
    signal = synthetic_volts()
    signal[0, 10] = np.nan
    with pytest.raises(ValueError, match="finite"):
        prepare(signal=signal)


def test_semg_quality_features_are_finite_normalized_heuristics():
    result = prepare()
    quality = result["quality"]
    assert quality.shape == (100, 4)
    assert np.isfinite(quality).all()
    assert np.all(quality >= 0)
    assert np.all(quality <= 1)
    assert np.allclose(quality[:, 0], 1.0)


def test_semg_quality_schema_reports_good_channel_fraction():
    statuses = ("good", "good", "good", "good", "good", "bad")
    result = prepare(statuses=statuses)
    assert result["quality"][:, 0] == pytest.approx(5.0 / 6.0)
