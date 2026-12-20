"""Versioned optical-input manifest and external wave-optics result validation.

This module defines a reproducible data contract. It does not implement RCWA,
FDTD, or coupled-wave solving and never fabricates solver results.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable

from oranthra.optics import GratingCase, GratingStatus, solve_sweep


def _positive(value: Any, name: str, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be numeric")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be numeric") from exc
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        bound = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be finite and {bound}")
    return number


def _required_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


@dataclass(frozen=True)
class ValidatedOpticalManifest:
    document: dict[str, Any]
    sha256: str

    @property
    def manifest_id(self) -> str:
        return self.document["manifest_id"]

    @property
    def solver_name(self) -> str:
        return self.document["solver"]["name"]

    @property
    def solver_version(self) -> str | None:
        return self.document["solver"]["version"]

    def material_index(self, material_id: str, wavelength_nm: float) -> complex:
        materials = {item["id"]: item for item in self.document["materials"]}
        if material_id not in materials:
            raise ValueError(f"unknown material_id: {material_id}")
        points = materials[material_id]["dispersion"]
        wavelength = _positive(wavelength_nm, "wavelength_nm")
        if wavelength < points[0]["wavelength_nm"] or wavelength > points[-1]["wavelength_nm"]:
            raise ValueError(f"wavelength {wavelength} nm is outside {material_id} dispersion data")
        for point in points:
            if wavelength == point["wavelength_nm"]:
                return complex(point["n_real"], point["n_imag"])
        for left, right in zip(points, points[1:]):
            if left["wavelength_nm"] < wavelength < right["wavelength_nm"]:
                t = (wavelength - left["wavelength_nm"]) / (right["wavelength_nm"] - left["wavelength_nm"])
                real = left["n_real"] + t * (right["n_real"] - left["n_real"])
                imag = left["n_imag"] + t * (right["n_imag"] - left["n_imag"])
                return complex(real, imag)
        raise ValueError("could not interpolate material dispersion")


def validate_optical_manifest(document: dict[str, Any]) -> ValidatedOpticalManifest:
    """Validate required geometry/material/solver inputs and hash canonical JSON."""
    if not isinstance(document, dict):
        raise ValueError("manifest root must be an object")
    doc = json.loads(json.dumps(document, allow_nan=False))
    if doc.get("schema_version") != "1.0":
        raise ValueError("unsupported optical manifest schema_version; expected '1.0'")
    _required_text(doc.get("manifest_id"), "manifest_id")

    geometry = doc.get("geometry")
    spectrum = doc.get("spectrum")
    media = doc.get("media")
    solver = doc.get("solver")
    polarization = doc.get("polarization")
    stack = doc.get("stack")
    aperture = doc.get("aperture")
    materials = doc.get("materials")
    for field_name, value in (("geometry", geometry), ("spectrum", spectrum), ("media", media),
                              ("solver", solver), ("polarization", polarization), ("stack", stack),
                              ("aperture", aperture)):
        if not isinstance(value, dict):
            raise ValueError(f"{field_name} must be an object")
    if not isinstance(materials, list) or not materials:
        raise ValueError("materials must be a non-empty list")

    wavelengths = spectrum.get("wavelengths_nm")
    if not isinstance(wavelengths, list) or not wavelengths:
        raise ValueError("spectrum.wavelengths_nm must be a non-empty list")
    waves = [_positive(value, "wavelength_nm") for value in wavelengths]
    if waves != sorted(set(waves)):
        raise ValueError("wavelengths_nm must be strictly increasing and unique")

    period = _positive(geometry.get("period_nm"), "geometry.period_nm")
    depth = _positive(geometry.get("groove_depth_nm"), "geometry.groove_depth_nm", allow_zero=True)
    if depth >= period:
        raise ValueError("groove_depth_nm must be smaller than period_nm for this screen")
    duty = _positive(geometry.get("duty_cycle"), "geometry.duty_cycle")
    if not 0 < duty < 1:
        raise ValueError("duty_cycle must lie strictly between 0 and 1")
    profile = _required_text(geometry.get("profile"), "geometry.profile").lower()
    if profile not in {"rectangular", "sinusoidal", "triangular", "blazed"}:
        raise ValueError("unsupported profile; choose rectangular, sinusoidal, triangular, or blazed")
    axis = _required_text(geometry.get("grating_axis"), "geometry.grating_axis").lower()
    if axis not in {"x", "y"}:
        raise ValueError("grating_axis must be x or y")
    angle = geometry.get("incident_angle_deg")
    azimuth = geometry.get("azimuth_deg", 0.0)
    angle = float(angle)
    azimuth = float(azimuth)
    if not math.isfinite(angle) or not -89.9 < angle < 89.9:
        raise ValueError("incident_angle_deg must be finite and between -89.9 and 89.9")
    if not math.isfinite(azimuth) or not -180 <= azimuth <= 180:
        raise ValueError("azimuth_deg must be finite and in [-180, 180]")
    orders = geometry.get("diffraction_orders")
    if not isinstance(orders, list) or not orders or any(isinstance(x, bool) or not isinstance(x, int) for x in orders):
        raise ValueError("diffraction_orders must be a non-empty integer list")
    if len(set(orders)) != len(orders):
        raise ValueError("diffraction_orders must be unique")

    material_map = {}
    for material in materials:
        if not isinstance(material, dict):
            raise ValueError("each material must be an object")
        material_id = _required_text(material.get("id"), "material.id")
        if material_id in material_map:
            raise ValueError(f"duplicate material id: {material_id}")
        dispersion = material.get("dispersion")
        if not isinstance(dispersion, list) or len(dispersion) < 2:
            raise ValueError(f"material {material_id} requires at least two dispersion samples")
        parsed = []
        for point in dispersion:
            if not isinstance(point, dict):
                raise ValueError("dispersion samples must be objects")
            wl = _positive(point.get("wavelength_nm"), "dispersion.wavelength_nm")
            n_real = _positive(point.get("n_real"), "dispersion.n_real")
            n_imag = _positive(point.get("n_imag"), "dispersion.n_imag", allow_zero=True)
            parsed.append({"wavelength_nm": wl, "n_real": n_real, "n_imag": n_imag})
        if [p["wavelength_nm"] for p in parsed] != sorted({p["wavelength_nm"] for p in parsed}):
            raise ValueError(f"dispersion samples for {material_id} must be strictly increasing")
        if waves[0] < parsed[0]["wavelength_nm"] or waves[-1] > parsed[-1]["wavelength_nm"]:
            raise ValueError(f"material {material_id} dispersion does not cover the full requested spectrum")
        material_map[material_id] = {"id": material_id, "dispersion": parsed}

    for key in ("incident", "output", "core", "cladding"):
        material_id = _required_text(media.get(key), f"media.{key}")
        if material_id not in material_map:
            raise ValueError(f"media.{key} references unknown material {material_id}")

    layers = stack.get("layers")
    if not isinstance(layers, list) or not layers:
        raise ValueError("stack.layers must contain at least one layer")
    for layer in layers:
        if not isinstance(layer, dict):
            raise ValueError("each stack layer must be an object")
        _required_text(layer.get("name"), "stack layer name")
        _positive(layer.get("thickness_nm"), "stack layer thickness_nm")
        material_id = _required_text(layer.get("material_id"), "stack layer material_id")
        if material_id not in material_map:
            raise ValueError(f"stack layer references unknown material {material_id}")

    solver_name = _required_text(solver.get("name"), "solver.name").lower()
    if solver_name not in {"rcwa", "coupled_wave", "fdtd"}:
        raise ValueError("solver.name must be rcwa, coupled_wave, or fdtd")
    solver_version = solver.get("version")
    if solver_version is not None:
        solver_version = _required_text(solver_version, "solver.version")
    harmonic_order = solver.get("harmonic_order")
    if isinstance(harmonic_order, bool) or not isinstance(harmonic_order, int) or not 1 <= harmonic_order <= 1000:
        raise ValueError("solver.harmonic_order must be an integer in [1, 1000]")
    convergence = _positive(solver.get("convergence_tolerance"), "solver.convergence_tolerance")
    energy_tolerance = _positive(solver.get("energy_conservation_tolerance"), "solver.energy_conservation_tolerance")
    if convergence >= 0.1 or energy_tolerance >= 0.1:
        raise ValueError("solver tolerances must be < 0.1")
    pol = _required_text(polarization.get("mode"), "polarization.mode").upper()
    if pol not in {"TE", "TM"}:
        raise ValueError("polarization.mode must be TE or TM; solve both separately if unpolarized")
    polarization_azimuth = float(polarization.get("azimuth_deg", azimuth))
    if not math.isfinite(polarization_azimuth) or not -180 <= polarization_azimuth <= 180:
        raise ValueError("polarization.azimuth_deg must be in [-180, 180]")

    for key in ("width_mm", "height_mm"):
        _positive(aperture.get(key), f"aperture.{key}")
    if "eye_box_width_mm" in aperture:
        _positive(aperture["eye_box_width_mm"], "aperture.eye_box_width_mm")
    if "eye_box_height_mm" in aperture:
        _positive(aperture["eye_box_height_mm"], "aperture.eye_box_height_mm")

    # Normalize known fields; keep a strict copy for hash identity and reproducibility.
    doc["geometry"]["period_nm"] = period
    doc["geometry"]["groove_depth_nm"] = depth
    doc["geometry"]["duty_cycle"] = duty
    doc["geometry"]["incident_angle_deg"] = angle
    doc["geometry"]["azimuth_deg"] = azimuth
    doc["geometry"]["profile"] = profile
    doc["geometry"]["grating_axis"] = axis
    doc["geometry"]["diffraction_orders"] = list(orders)
    doc["spectrum"]["wavelengths_nm"] = waves
    doc["materials"] = [material_map[m["id"]] for m in materials]
    doc["solver"]["name"] = solver_name
    doc["solver"]["version"] = solver_version
    doc["polarization"]["mode"] = pol
    doc["polarization"]["azimuth_deg"] = polarization_azimuth
    canonical = json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return ValidatedOpticalManifest(doc, digest)


def load_optical_manifest(path: str | Path) -> ValidatedOpticalManifest:
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read optical manifest {path}") from exc
    return validate_optical_manifest(document)


def build_scalar_screen_cases(manifest: ValidatedOpticalManifest) -> list[GratingCase]:
    """Build comparable scalar cases using real indices from the versioned manifest.

    The scalar screen uses only real refractive indices and ignores material
    absorption, grating profile, multilayer coupling and polarization.
    """
    geometry, media = manifest.document["geometry"], manifest.document["media"]
    cases = []
    for wl in manifest.document["spectrum"]["wavelengths_nm"]:
        n_in = manifest.material_index(media["incident"], wl).real
        n_out = manifest.material_index(media["output"], wl).real
        n_core = manifest.material_index(media["core"], wl).real
        n_clad = manifest.material_index(media["cladding"], wl).real
        for order in geometry["diffraction_orders"]:
            cases.append(GratingCase(
                wavelength_nm=wl, period_nm=geometry["period_nm"],
                incident_angle_deg=geometry["incident_angle_deg"],
                incident_index=n_in, output_index=n_out, diffraction_order=order,
                core_index=n_core, cladding_index=n_clad,
                case_id=f"{manifest.manifest_id}-wl{wl:g}-m{order}",
            ))
    return cases


@dataclass(frozen=True)
class WaveOpticsComparisonRow:
    wavelength_nm: float
    diffraction_order: int
    scalar_propagating: bool
    solver_propagating: bool
    propagation_agrees: bool
    scalar_output_angle_deg: float | None
    solver_output_angle_deg: float | None
    absolute_angle_error_deg: float | None
    solver_efficiency_fraction: float
    channel: str
    note: str


def validate_waveoptics_result_set(
    manifest: ValidatedOpticalManifest,
    rows: Iterable[dict[str, Any]],
) -> list[WaveOpticsComparisonRow]:
    """Validate externally generated RCWA/FDTD/coupled-wave rows against a pinned manifest.

    Required rows cover each requested wavelength × order × (reflection, transmission).
    Efficiencies are fractions normalized to incident power, and total reflected plus
    transmitted power over represented orders must not exceed one plus manifest tolerance.
    """
    if not manifest.solver_version:
        raise ValueError("pin solver.version before importing solver results")
    parsed = {}
    waves = manifest.document["spectrum"]["wavelengths_nm"]
    orders = manifest.document["geometry"]["diffraction_orders"]
    solver = manifest.document["solver"]
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each wave-optics result must be an object")
        if row.get("manifest_sha256") != manifest.sha256:
            raise ValueError("wave-optics result manifest_sha256 does not match this input manifest")
        if row.get("solver_name") != solver["name"] or row.get("solver_version") != solver["version"]:
            raise ValueError("wave-optics solver name/version does not match pinned manifest")
        wl = _positive(row.get("wavelength_nm"), "result.wavelength_nm")
        if wl not in waves:
            raise ValueError(f"result wavelength {wl} is not requested in manifest")
        order = row.get("diffraction_order")
        if isinstance(order, bool) or not isinstance(order, int) or order not in orders:
            raise ValueError("result diffraction_order is not requested in manifest")
        channel = row.get("channel")
        if channel not in {"reflection", "transmission"}:
            raise ValueError("result channel must be reflection or transmission")
        propagating = row.get("propagating")
        if not isinstance(propagating, bool):
            raise ValueError("result propagating must be boolean")
        efficiency = _positive(row.get("efficiency_fraction"), "result.efficiency_fraction", allow_zero=True)
        if efficiency > 1.0 + solver["energy_conservation_tolerance"]:
            raise ValueError("per-order efficiency exceeds incident power")
        angle = row.get("output_angle_deg")
        if propagating:
            if angle is None:
                raise ValueError("propagating result requires output_angle_deg")
            angle = float(angle)
            if not math.isfinite(angle) or not -90.0 <= angle <= 90.0:
                raise ValueError("output_angle_deg must be finite and in [-90, 90]")
        elif angle is not None:
            raise ValueError("non-propagating result must not report a real output angle")
        key = (wl, order, channel)
        if key in parsed:
            raise ValueError(f"duplicate result row: {key}")
        parsed[key] = {
            "propagating": propagating,
            "angle": angle,
            "efficiency": efficiency,
        }
    required = {(wl, order, channel) for wl in waves for order in orders for channel in ("reflection", "transmission")}
    missing = required - set(parsed)
    extra = set(parsed) - required
    if missing or extra:
        raise ValueError(f"incomplete or extra wave-optics result grid; missing={sorted(missing)}, extra={sorted(extra)}")
    tol = solver["energy_conservation_tolerance"]
    for wl in waves:
        total = sum(parsed[(wl, order, channel)]["efficiency"] for order in orders for channel in ("reflection", "transmission"))
        if total > 1.0 + tol:
            raise ValueError(f"energy-conservation gate failed at {wl} nm: reflected+transmitted={total:.8g}")
    scalar_results = solve_sweep(build_scalar_screen_cases(manifest))
    scalar_by_key = {(case.wavelength_nm, case.diffraction_order): result
                     for case, result in zip(build_scalar_screen_cases(manifest), scalar_results)}
    comparisons = []
    for wl in waves:
        for order in orders:
            scalar = scalar_by_key[(wl, order)]
            solver_result = parsed[(wl, order, "transmission")]
            scalar_propagating = scalar.status is not GratingStatus.NON_PROPAGATING
            solver_propagating = solver_result["propagating"]
            angle_error = None
            if scalar.output_angle_deg is not None and solver_result["angle"] is not None:
                angle_error = abs(scalar.output_angle_deg - solver_result["angle"])
            comparisons.append(WaveOpticsComparisonRow(
                wl, order, scalar_propagating, solver_propagating,
                scalar_propagating == solver_propagating,
                scalar.output_angle_deg, solver_result["angle"], angle_error,
                solver_result["efficiency"], "transmission",
                "geometric scalar ignores profile, coupling, polarization and multilayer effects; compare only under identical angle/index conventions",
            ))
    return comparisons
