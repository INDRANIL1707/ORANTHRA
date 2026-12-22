import json
from pathlib import Path
import pytest
from hardware.models.product_cocodesign import (
    raw_image_rate_bps, raw_biosignal_rate_bps, link_capacity_bps,
    battery_runtime_h, battery_required_wh, profile_budget,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'docs/product/PRODUCT_PROFILES_v0.6.json').read_text())
PROFILES = {p['profile_id']: p for p in DATA['profiles']}
ASSUMPTIONS = DATA['global_assumptions']


def test_active_pixel_math_mono_and_binocular():
    mono = raw_image_rate_bps(1920, 1080, 90, 24, 1)
    stereo = raw_image_rate_bps(1920, 1080, 90, 24, 2)
    assert mono == pytest.approx(4.478976e9)
    assert stereo == pytest.approx(8.957952e9)


def test_biosignal_payload_is_small_but_quality_and_timing_still_matter():
    assert raw_biosignal_rate_bps(8, 2000, 24) == pytest.approx(384000)


def test_capacity_estimate_is_raw_plus_overhead_divided_by_utilization():
    assert link_capacity_bps(1e9, 0.2, 0.7) == pytest.approx(1.714285714e9)
    with pytest.raises(ValueError):
        link_capacity_bps(1e9, 0.2, 0)
    assert link_capacity_bps(1e9, 1.0, 0.7) == pytest.approx(2.857142857e9)
    with pytest.raises(ValueError):
        link_capacity_bps(1e9, 10.0, 0.7)


def test_host_assisted_monocular_profile_exposes_budget_conflicts():
    row = profile_budget(PROFILES['P1_HOST_ASSISTED_MONO'], ASSUMPTIONS)
    assert row['latency_allocated_critical_path_ms'] == pytest.approx(21.0)
    assert row['latency_budget_ms'] == pytest.approx(20.0)
    assert row['latency_margin_ms_assumed'] == pytest.approx(-1.0)
    assert row['total_mass_g_for_target_runtime_estimated'] > row['target_mass_g']
    assert row['battery_wh_required_for_target_runtime_estimated'] > row['battery_wh_assumed']
    assert row['latency_allocations_are_measured'] is False


def test_binocular_scenario_does_not_hide_mass_conflict_behind_latency_margin():
    row = profile_budget(PROFILES['P2_BINOCULAR_SPATIAL'], ASSUMPTIONS)
    assert row['latency_margin_ms_assumed'] == pytest.approx(4.0)
    assert row['mass_target_excess_g_estimated'] > 100.0
    assert row['runtime_h_estimated'] < 1.0
    assert row['all_numeric_values_are_requirements'] is False


def test_zero_battery_is_an_external_power_profile_not_zero_runtime():
    row = profile_budget(PROFILES['P0_BENCH_REFERENCE'], ASSUMPTIONS)
    assert row['runtime_h_estimated'] is None
    assert row['battery_wh_required_for_target_runtime_estimated'] > 0


def test_input_validation_rejects_invalid_rates_and_efficiencies():
    with pytest.raises(ValueError):
        raw_image_rate_bps(0, 720, 60, 24)
    with pytest.raises(ValueError):
        raw_biosignal_rate_bps(8, -1, 24)
    with pytest.raises(ValueError):
        battery_runtime_h(4, 2, 1.1, 0.9)


def test_profile_budget_keeps_independent_links_separate():
    row = profile_budget(PROFILES['P1_HOST_ASSISTED_MONO'], ASSUMPTIONS)
    assert row['aggregate_raw_flows_gbps_not_a_single_bus'] > row['display_raw_total_gbps']
    assert 'not_a_single_bus' in 'aggregate_raw_flows_gbps_not_a_single_bus'


def test_input_validation_rejects_nan_and_infinite_values():
    for invalid in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            raw_image_rate_bps(1920, 1080, invalid, 24)
        with pytest.raises(ValueError):
            raw_biosignal_rate_bps(8, invalid, 24)
        with pytest.raises(ValueError):
            link_capacity_bps(invalid, 0.2, 0.7)
        with pytest.raises(ValueError):
            battery_runtime_h(invalid, 2.0, 0.8, 0.9)
