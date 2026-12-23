from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / 'models'))
from reduced_order_screens import OpticalConfig, ThermalConfig, HingeConfig, optical_kspace, simulate_thermal, simulate_hinge


def test_optical_model_keeps_propagation_sign_and_reports_channel_margin():
    result = optical_kspace(OpticalConfig(), 101)
    assert len(result['channels']) == 3
    assert all(np.isfinite(row['minimum_guided_margin']) for row in result['channels'])
    assert all(0 <= row['guided_fraction'] <= 1 for row in result['channels'])


def test_optical_model_rejects_field_beyond_forward_hemisphere():
    with pytest.raises(ValueError, match='forward hemisphere'):
        optical_kspace(OpticalConfig(chief_deg=75, half_field_deg=20))


def test_optical_model_rejects_invalid_period():
    with pytest.raises(ValueError):
        optical_kspace(OpticalConfig(period_um=0))


def test_zero_power_thermal_model_stays_at_ambient():
    result = simulate_thermal(ThermalConfig(duration_s=100), lambda _t: (0, 0, 0))
    assert np.allclose(np.asarray(result['temperature_c']), 25.0, atol=1e-8)


def test_positive_thermal_load_increases_temperature():
    result = simulate_thermal(ThermalConfig(duration_s=300), lambda _t: (0.8, 0.2, 0.05))
    assert result['peak_temperature_c'] > 25
    assert all(t >= 25 for t in result['end_temperature_c'])


def test_thermal_model_rejects_non_symmetric_conductance():
    cfg = ThermalConfig(pair_g_w_k=((0, 1, 0), (0, 0, 0), (0, 0, 0)))
    with pytest.raises(ValueError, match='symmetric'):
        simulate_thermal(cfg, lambda _t: (0, 0, 0))


def test_hinge_model_is_finite_and_damped():
    result = simulate_hinge(HingeConfig())
    theta = np.asarray(result['angle_deg'])
    assert np.all(np.isfinite(theta))
    assert result['natural_frequency_hz'] > 0
    assert result['damping_ratio'] > 0
    assert abs(theta[-1]) < abs(theta[0])


def test_hinge_model_rejects_nonphysical_inertia():
    with pytest.raises(ValueError):
        simulate_hinge(HingeConfig(inertia_kg_m2=0))
