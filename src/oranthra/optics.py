"""Scalar grating feasibility screen for ORANTHRA ODE.

This is geometric/spectral pre-screening only. It does not predict efficiency,
MTF, eye-box, polarization response, waveguide losses or a complete wave-optics
solution. Real trade studies require measured layer-stack/profile/material data.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math


class GratingStatus(str, Enum):
    PROPAGATING_GUIDED = "propagating_guided"
    PROPAGATING_UNGUIDED = "propagating_unguided"
    NON_PROPAGATING = "non_propagating"
    NO_TIR_CONTRAST = "no_tir_contrast"


@dataclass(frozen=True)
class GratingCase:
    wavelength_nm: float
    period_nm: float
    incident_angle_deg: float
    incident_index: float
    output_index: float
    diffraction_order: int
    core_index: float
    cladding_index: float
    case_id: str = "case"

    def __post_init__(self) -> None:
        numeric_positive = {
            "wavelength_nm": self.wavelength_nm,
            "period_nm": self.period_nm,
            "incident_index": self.incident_index,
            "output_index": self.output_index,
            "core_index": self.core_index,
            "cladding_index": self.cladding_index,
        }
        for name, value in numeric_positive.items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if not math.isfinite(self.incident_angle_deg) or not -90.0 < self.incident_angle_deg < 90.0:
            raise ValueError("incident angle must be finite and strictly between -90 and 90 degrees")
        if isinstance(self.diffraction_order, bool) or not isinstance(self.diffraction_order, int):
            raise ValueError("diffraction_order must be an integer")
        if not self.case_id.strip():
            raise ValueError("case_id is required")


@dataclass(frozen=True)
class GratingResult:
    case_id: str
    wavelength_nm: float
    period_nm: float
    incident_angle_deg: float
    diffraction_order: int
    sin_output_angle: float
    propagating: bool
    output_angle_deg: float | None
    critical_angle_deg: float | None
    tir_margin_deg: float | None
    propagation_margin: float | None
    angular_dispersion_deg_per_nm: float | None
    status: GratingStatus
    model_version: str = "scalar-grating-screen-v0.1"


def solve_grating(case: GratingCase) -> GratingResult:
    """Solve n_out sin(theta_out) = n_in sin(theta_in) + m lambda / period.

    All angles are measured from the interface normal. The sign of diffraction
    order chooses the tangential grating momentum direction. Units of wavelength
    and period must both be nm. The TIR comparison uses |theta_out| against the
    core/cladding critical angle and is only a guided-angle eligibility proxy.
    """
    theta_in = math.radians(case.incident_angle_deg)
    sin_out = (
        case.incident_index * math.sin(theta_in)
        + case.diffraction_order * case.wavelength_nm / case.period_nm
    ) / case.output_index
    propagating = abs(sin_out) <= 1.0
    core_has_tir_contrast = case.core_index > case.cladding_index
    critical = (
        math.degrees(math.asin(case.cladding_index / case.core_index))
        if core_has_tir_contrast else None
    )
    if not propagating:
        return GratingResult(
            case.case_id, case.wavelength_nm, case.period_nm, case.incident_angle_deg,
            case.diffraction_order, sin_out, False, None, critical, None,
            1.0 - abs(sin_out), None, GratingStatus.NON_PROPAGATING,
        )

    # Floating-point roundoff can put a theoretically grazing result just outside [-1, 1].
    sin_clamped = max(-1.0, min(1.0, sin_out))
    theta_out = math.degrees(math.asin(sin_clamped))
    cosine = math.sqrt(max(0.0, 1.0 - sin_clamped * sin_clamped))
    dispersion = None if cosine < 1e-7 else (
        case.diffraction_order / (case.output_index * case.period_nm * cosine)
        * 180.0 / math.pi
    )
    if not core_has_tir_contrast:
        status = GratingStatus.NO_TIR_CONTRAST
        tir_margin = None
    else:
        tir_margin = abs(theta_out) - critical
        status = (
            GratingStatus.PROPAGATING_GUIDED
            if tir_margin > 0.0 else GratingStatus.PROPAGATING_UNGUIDED
        )
    return GratingResult(
        case.case_id, case.wavelength_nm, case.period_nm, case.incident_angle_deg,
        case.diffraction_order, sin_out, True, theta_out, critical, tir_margin,
        1.0 - abs(sin_out), dispersion, status,
    )


def solve_sweep(cases: list[GratingCase]) -> list[GratingResult]:
    """Evaluate a deterministic parameter sweep in caller-supplied order."""
    return [solve_grating(case) for case in cases]
