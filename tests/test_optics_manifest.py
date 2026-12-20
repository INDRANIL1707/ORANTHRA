import copy
import json
from pathlib import Path

import pytest

from oranthra.optics_manifest import (
    build_scalar_screen_cases,
    load_optical_manifest,
    validate_optical_manifest,
    validate_waveoptics_result_set,
)


MANIFEST_PATH = Path("optics/input_manifest_v1.json")


def test_versioned_manifest_loads_with_deterministic_hash_and_coverage():
    manifest = load_optical_manifest(MANIFEST_PATH)
    assert len(manifest.sha256) == 64
    assert manifest.sha256 == load_optical_manifest(MANIFEST_PATH).sha256
    assert manifest.solver_name == "rcwa"
    assert manifest.solver_version is None  # intentionally unpinned until a solver is actually selected
    assert manifest.material_index("core", 500).real == pytest.approx(1.8033333333)
    cases = build_scalar_screen_cases(manifest)
    assert len(cases) == 9
    assert cases[0].wavelength_nm == 450 and cases[-1].wavelength_nm == 630


def test_manifest_rejects_uncovered_dispersion_duplicate_orders_and_bad_duty_cycle():
    original = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    bad = copy.deepcopy(original)
    bad["materials"][0]["dispersion"] = bad["materials"][0]["dispersion"][:1]
    with pytest.raises(ValueError):
        validate_optical_manifest(bad)
    bad = copy.deepcopy(original)
    bad["geometry"]["diffraction_orders"] = [0, 0]
    with pytest.raises(ValueError):
        validate_optical_manifest(bad)
    bad = copy.deepcopy(original)
    bad["geometry"]["duty_cycle"] = 1.0
    with pytest.raises(ValueError):
        validate_optical_manifest(bad)


def _pinned_manifest():
    raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    raw["solver"]["version"] = "test-fixture-not-a-real-solver"
    return validate_optical_manifest(raw)


def _synthetic_rows(manifest, efficiency=0.1):
    result = []
    for wavelength in manifest.document["spectrum"]["wavelengths_nm"]:
        for order in manifest.document["geometry"]["diffraction_orders"]:
            scalar_case = next(c for c in build_scalar_screen_cases(manifest)
                               if c.wavelength_nm == wavelength and c.diffraction_order == order)
            from oranthra.optics import solve_grating, GratingStatus
            scalar = solve_grating(scalar_case)
            for channel in ("reflection", "transmission"):
                propagating = scalar.status is not GratingStatus.NON_PROPAGATING
                result.append({
                    "manifest_sha256": manifest.sha256,
                    "solver_name": manifest.solver_name,
                    "solver_version": manifest.solver_version,
                    "wavelength_nm": wavelength,
                    "diffraction_order": order,
                    "channel": channel,
                    "propagating": propagating,
                    "output_angle_deg": scalar.output_angle_deg if propagating else None,
                    "efficiency_fraction": efficiency / (2 * len(manifest.document["geometry"]["diffraction_orders"])),
                })
    return result


def test_wave_result_validation_requires_pinned_solver_manifest_and_complete_grid():
    unpinned = load_optical_manifest(MANIFEST_PATH)
    with pytest.raises(ValueError, match="pin solver.version"):
        validate_waveoptics_result_set(unpinned, [])
    manifest = _pinned_manifest()
    rows = _synthetic_rows(manifest)
    comparison = validate_waveoptics_result_set(manifest, rows)
    assert len(comparison) == 9
    assert all(x.propagation_agrees for x in comparison)
    assert all(x.absolute_angle_error_deg == pytest.approx(0.0) for x in comparison if x.scalar_propagating)


def test_wave_result_rejects_wrong_hash_duplicate_missing_order_and_energy_violation():
    manifest = _pinned_manifest()
    rows = _synthetic_rows(manifest)
    bad = copy.deepcopy(rows)
    bad[0]["manifest_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="manifest_sha256"):
        validate_waveoptics_result_set(manifest, bad)
    bad = copy.deepcopy(rows)
    bad.pop()
    with pytest.raises(ValueError, match="incomplete"):
        validate_waveoptics_result_set(manifest, bad)
    bad = copy.deepcopy(rows)
    bad[1]["efficiency_fraction"] = 0.99
    with pytest.raises(ValueError, match="energy-conservation"):
        validate_waveoptics_result_set(manifest, bad)


def test_wave_result_rejects_angle_for_nonpropagating_and_solver_version_mismatch():
    manifest = _pinned_manifest()
    rows = _synthetic_rows(manifest)
    nonprop = next(r for r in rows if not r["propagating"])
    nonprop["output_angle_deg"] = 30.0
    with pytest.raises(ValueError, match="non-propagating"):
        validate_waveoptics_result_set(manifest, rows)
    rows = _synthetic_rows(manifest)
    rows[0]["solver_version"] = "some-other-version"
    with pytest.raises(ValueError, match="solver name/version"):
        validate_waveoptics_result_set(manifest, rows)
