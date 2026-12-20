import math
import pytest

from oranthra.optics import GratingCase, GratingStatus, solve_grating, solve_sweep


def case(**kwargs):
    values = dict(
        wavelength_nm=532.0, period_nm=400.0, incident_angle_deg=0.0,
        incident_index=1.0, output_index=1.8, diffraction_order=1,
        core_index=1.8, cladding_index=1.5, case_id="test",
    )
    values.update(kwargs)
    return GratingCase(**values)


def test_grating_equation_and_output_angle_are_consistent():
    item = case()
    result = solve_grating(item)
    expected_sin = (1.0 * math.sin(math.radians(0.0)) + 532.0 / 400.0) / 1.8
    assert result.sin_output_angle == pytest.approx(expected_sin)
    assert result.output_angle_deg == pytest.approx(math.degrees(math.asin(expected_sin)))
    assert result.propagating


def test_guided_angle_eligibility_uses_core_cladding_critical_angle():
    result = solve_grating(case(wavelength_nm=630.0, period_nm=400.0))
    expected_critical = math.degrees(math.asin(1.5 / 1.8))
    assert result.critical_angle_deg == pytest.approx(expected_critical)
    assert result.status is GratingStatus.PROPAGATING_GUIDED
    assert result.tir_margin_deg > 0


def test_non_propagating_order_is_explicit_not_clamped_into_a_ray():
    result = solve_grating(case(wavelength_nm=630.0, period_nm=350.0, incident_angle_deg=10.0))
    assert not result.propagating
    assert result.output_angle_deg is None
    assert result.status is GratingStatus.NON_PROPAGATING
    assert result.propagation_margin < 0


def test_zeroth_order_has_no_grating_dispersion():
    result = solve_grating(case(diffraction_order=0, incident_angle_deg=10.0))
    assert result.propagating
    assert result.status is GratingStatus.PROPAGATING_UNGUIDED
    assert result.angular_dispersion_deg_per_nm == pytest.approx(0.0)


def test_diffraction_order_sign_selects_opposite_tangential_momentum():
    plus = solve_grating(case(diffraction_order=1))
    minus = solve_grating(case(diffraction_order=-1))
    assert plus.output_angle_deg > 0
    assert minus.output_angle_deg < 0


def test_no_core_cladding_index_contrast_is_not_reported_as_tir():
    result = solve_grating(case(core_index=1.5, cladding_index=1.5))
    assert result.critical_angle_deg is None
    assert result.tir_margin_deg is None
    assert result.status is GratingStatus.NO_TIR_CONTRAST


@pytest.mark.parametrize("changes", [
    {"wavelength_nm": 0},
    {"period_nm": -1},
    {"output_index": float("nan")},
    {"incident_angle_deg": 90},
    {"diffraction_order": True},
    {"case_id": ""},
])
def test_invalid_grating_parameters_are_rejected(changes):
    with pytest.raises(ValueError):
        case(**changes)


def test_sweep_preserves_input_order_and_reports_all_statuses():
    cases = [
        case(case_id="guided", wavelength_nm=630.0, period_nm=400.0),
        case(case_id="evanescent", wavelength_nm=630.0, period_nm=350.0, incident_angle_deg=10.0),
        case(case_id="unguided", wavelength_nm=450.0, period_nm=400.0),
    ]
    results = solve_sweep(cases)
    assert [r.case_id for r in results] == ["guided", "evanescent", "unguided"]
    assert results[0].status is GratingStatus.PROPAGATING_GUIDED
    assert results[1].status is GratingStatus.NON_PROPAGATING
    assert results[2].status in {GratingStatus.PROPAGATING_UNGUIDED, GratingStatus.PROPAGATING_GUIDED}
