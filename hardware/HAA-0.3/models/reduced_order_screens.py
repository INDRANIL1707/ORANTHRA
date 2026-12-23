"""ORANTHRA HAA-0.3 reduced-order engineering screens.

These are explicit, low-order models. They are not RCWA/FDTD, non-sequential ray
tracing, FEM/CFD, Blender/Isaac simulations, or measurements of a physical mule.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from pathlib import Path
import json
import math

import numpy as np
from scipy.integrate import solve_ivp


@dataclass(frozen=True)
class OpticalConfig:
    wavelengths_um: tuple[float, ...] = (0.46, 0.53, 0.63)
    period_um: float = 1.10
    n_core: float = 1.80
    n_clad: float = 1.00
    chief_deg: float = 68.0
    half_field_deg: float = 20.0
    order: int = 1


def optical_kspace(config: OpticalConfig, samples: int = 401) -> dict:
    """Positive-order 1-D grating guided-domain test, k_parallel/k0 units."""
    if config.period_um <= 0 or config.n_core <= config.n_clad:
        raise ValueError("invalid period or index interval")
    if config.half_field_deg < 0 or config.half_field_deg >= 90:
        raise ValueError("half_field_deg must be in [0,90)")
    if abs(config.chief_deg) + config.half_field_deg >= 90:
        raise ValueError("field extent crosses the forward-hemisphere boundary")
    if samples < 3:
        raise ValueError("samples must be >= 3")
    field = np.linspace(-config.half_field_deg, config.half_field_deg, samples)
    theta = np.deg2rad(config.chief_deg + field)
    rows = []
    for wavelength in config.wavelengths_um:
        # Do not fold negative propagation with abs(): it is a different path/order.
        kx = np.sin(theta) + config.order * wavelength / config.period_um
        guided = (kx > config.n_clad) & (kx < config.n_core)
        margin = np.minimum(kx - config.n_clad, config.n_core - kx)
        i = int(np.argmin(margin))
        rows.append({
            "wavelength_um": wavelength,
            "guided_fraction": float(guided.mean()),
            "minimum_guided_margin": float(margin.min()),
            "worst_field_deg": float(field[i]),
            "min_kx": float(kx.min()),
            "max_kx": float(kx.max()),
        })
    return {
        "evidence_class": "SIMULATED_REDUCED_ORDER",
        "model": "positive first-order tangential k-space screen",
        "assumptions": asdict(config),
        "all_channels_guided": all(r["guided_fraction"] == 1.0 for r in rows),
        "channels": rows,
        "not_modelled": ["diffraction efficiency", "polarization", "waveguide leakage",
                         "finite pupil expansion", "MTF", "ghosts", "stray light",
                         "fabrication sensitivity", "eye-safety"],
    }


def optimize_optical(config: OpticalConfig, period_range=(0.7, 1.8),
                     chief_range=(35.0, 69.9), grid=101) -> dict:
    """Maximize worst guided-domain margin; a screening objective, not an optical optimizer."""
    chief_max = min(chief_range[1], 90.0 - config.half_field_deg - 1e-3)
    best = None
    for period in np.linspace(*period_range, grid):
        for chief in np.linspace(chief_range[0], chief_max, grid):
            trial = OpticalConfig(config.wavelengths_um, float(period), config.n_core,
                                  config.n_clad, float(chief), config.half_field_deg, config.order)
            report = optical_kspace(trial, 101)
            margin = min(x["minimum_guided_margin"] for x in report["channels"])
            if best is None or margin > best["minimum_margin"]:
                best = {"minimum_margin": float(margin), "period_um": float(period),
                        "chief_deg": float(chief), "report": report}
    return {"evidence_class": "SIMULATED_REDUCED_ORDER",
            "objective": "maximize worst channel/field guided-domain margin",
            "search_grid": grid, "best": best}


@dataclass(frozen=True)
class ThermalConfig:
    capacitance_j_k: tuple[float, float, float] = (7.0, 2.5, 14.0)
    ambient_g_w_k: tuple[float, float, float] = (0.16, 0.08, 0.22)
    pair_g_w_k: tuple[tuple[float, ...], ...] = (
        (0.0, 0.035, 0.075), (0.035, 0.0, 0.11), (0.075, 0.11, 0.0))
    ambient_c: float = 25.0
    duration_s: float = 1800.0
    samples: int = 361


def simulate_thermal(config: ThermalConfig, power_fn) -> dict:
    c = np.asarray(config.capacitance_j_k, dtype=float)
    ga = np.asarray(config.ambient_g_w_k, dtype=float)
    pair = np.asarray(config.pair_g_w_k, dtype=float)
    if c.shape != (3,) or ga.shape != (3,) or pair.shape != (3, 3):
        raise ValueError("three thermal nodes required")
    if np.any(c <= 0) or np.any(ga < 0) or np.any(pair < 0) or not np.allclose(pair, pair.T):
        raise ValueError("thermal network must be passive and symmetric")
    g = np.diag(ga + pair.sum(axis=1)) - pair

    def rhs(t, rise):
        power = np.asarray(power_fn(t), dtype=float)
        if power.shape != (3,) or np.any(power < 0) or not np.all(np.isfinite(power)):
            raise ValueError("power_fn must return three finite non-negative values")
        return (power - g @ rise) / c

    t = np.linspace(0, config.duration_s, config.samples)
    sol = solve_ivp(rhs, (0, config.duration_s), np.zeros(3), t_eval=t,
                    rtol=1e-8, atol=1e-10)
    if not sol.success:
        raise RuntimeError(sol.message)
    temp = config.ambient_c + sol.y.T
    idx = np.unravel_index(np.argmax(temp), temp.shape)
    return {
        "evidence_class": "SIMULATED_REDUCED_ORDER",
        "model": "three-node lumped thermal RC",
        "node_order": ["compute_island", "display_optical_module", "frame_temple_carrier"],
        "time_s": t.tolist(), "temperature_c": temp.tolist(),
        "peak_temperature_c": float(temp[idx]),
        "peak_node": ["compute_island", "display_optical_module", "frame_temple_carrier"][idx[1]],
        "end_temperature_c": temp[-1].tolist(),
        "assumptions": asdict(config),
        "not_modelled": ["CFD", "FEM", "contact resistance identification",
                         "wearer heat transfer", "material calibration", "safety limits"],
    }


@dataclass(frozen=True)
class HingeConfig:
    inertia_kg_m2: float = 2.0e-5
    stiffness_nm_rad: float = 0.025
    damping_nms_rad: float = 4.0e-4
    initial_angle_deg: float = 18.0
    duration_s: float = 2.0
    samples: int = 1001


def simulate_hinge(config: HingeConfig) -> dict:
    if config.inertia_kg_m2 <= 0 or config.stiffness_nm_rad <= 0 or config.damping_nms_rad < 0:
        raise ValueError("inertia/stiffness must be positive and damping non-negative")
    inertia, stiffness, damping = config.inertia_kg_m2, config.stiffness_nm_rad, config.damping_nms_rad

    def rhs(_t, state):
        angle, velocity = state
        return velocity, -(damping * velocity + stiffness * angle) / inertia

    t = np.linspace(0, config.duration_s, config.samples)
    init = (math.radians(config.initial_angle_deg), 0.0)
    sol = solve_ivp(rhs, (0, config.duration_s), init, t_eval=t, rtol=1e-9, atol=1e-11)
    if not sol.success:
        raise RuntimeError(sol.message)
    wn = math.sqrt(stiffness / inertia)
    zeta = damping / (2 * math.sqrt(stiffness * inertia))
    return {
        "evidence_class": "SIMULATED_REDUCED_ORDER",
        "model": "linear torsional hinge release",
        "time_s": t.tolist(), "angle_deg": np.rad2deg(sol.y[0]).tolist(),
        "angular_velocity_rad_s": sol.y[1].tolist(),
        "natural_frequency_hz": wn / (2 * math.pi), "damping_ratio": zeta,
        "assumptions": asdict(config),
        "not_modelled": ["Coulomb friction", "backlash", "hard-stop contact",
                         "flexural coupling", "fatigue", "measured material data"],
    }


def write_baseline(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    optical = optimize_optical(OpticalConfig())
    thermal_cfg = ThermalConfig()
    # Synthetic profile: burst during setup, then lower sustained draw.
    thermal = simulate_thermal(
        thermal_cfg,
        lambda t: (1.25 if t < 300 else 0.55,
                   0.42 if t < 900 else 0.25,
                   0.08 if t < 900 else 0.04))
    hinge = simulate_hinge(HingeConfig())
    payload = {"optical": optical, "thermal": thermal, "hinge": hinge,
               "overall_evidence_class": "SIMULATED_REDUCED_ORDER",
               "warning": "All parameters are scenario placeholders, not measured hardware values."}
    (out_dir / "haa03_baseline_screens.json").write_text(json.dumps(payload, indent=2) + "\n")
    return payload


if __name__ == "__main__":
    result = write_baseline(Path(__file__).resolve().parents[1] / "results")
    print(json.dumps({
        "optical_best": result["optical"]["best"],
        "thermal_peak_c": result["thermal"]["peak_temperature_c"],
        "thermal_peak_node": result["thermal"]["peak_node"],
        "hinge_natural_frequency_hz": result["hinge"]["natural_frequency_hz"],
        "hinge_damping_ratio": result["hinge"]["damping_ratio"],
    }, indent=2))
