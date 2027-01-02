"""First-order optical budget screens; not a waveguide/optical prescription."""
from __future__ import annotations
import math


def _positive(x: float, name: str) -> float:
    x=float(x)
    if not math.isfinite(x) or x <= 0:
        raise ValueError(f"{name} must be finite and > 0")
    return x


def pixels_per_degree(samples: int, fov_deg: float) -> float:
    if isinstance(samples,bool) or int(samples)!=samples or samples<=0:
        raise ValueError("samples must be a positive integer")
    fov=_positive(fov_deg,"fov_deg")
    if fov>=180: raise ValueError("fov_deg must be < 180")
    return samples/fov


def rectangular_solid_angle(horizontal_fov_deg: float, vertical_fov_deg: float) -> float:
    h=math.radians(_positive(horizontal_fov_deg,"horizontal_fov_deg"))
    v=math.radians(_positive(vertical_fov_deg,"vertical_fov_deg"))
    if h>=math.pi or v>=math.pi: raise ValueError("FOV must be < 180 degrees")
    return 4*math.atan(math.tan(h/2)*math.tan(v/2))


def etendue_screen(area_m2: float, solid_angle_sr: float, refractive_index: float=1.0) -> float:
    """Small-angle G ~= n^2*A*Omega; integrate full radiance for final design."""
    return _positive(refractive_index,"n")**2*_positive(area_m2,"area")*_positive(solid_angle_sr,"solid_angle")


def uniform_pupil_capture_fraction(pupil_diameter_m: float, eyebox_width_m: float,
                                   eyebox_height_m: float) -> float:
    d=_positive(pupil_diameter_m,"pupil_diameter_m")
    w=_positive(eyebox_width_m,"eyebox_width_m")
    h=_positive(eyebox_height_m,"eyebox_height_m")
    return min(1.0,math.pi*(d/2)**2/(w*h))


def extraction_profile(zone_count: int, input_power_w: float,
                       propagation_survival: float=1.0) -> list[dict[str,float]]:
    """Idealized equal-output scalar extraction with per-segment survival."""
    if isinstance(zone_count,bool) or int(zone_count)!=zone_count or zone_count<1:
        raise ValueError("zone_count must be a positive integer")
    p0=_positive(input_power_w,"input_power_w")
    a=float(propagation_survival)
    if not math.isfinite(a) or not 0<a<=1: raise ValueError("survival must be in (0,1]")
    target=p0/sum(a**(-i) for i in range(zone_count))
    power=p0; rows=[]
    for i in range(zone_count):
        extracted=min(power,target)
        rows.append({"zone":float(i),"incident_power_w":power,
                     "local_extraction_fraction":extracted/power,
                     "extracted_power_w":extracted,"remaining_power_w":power-extracted})
        power=(power-extracted)*a
    return rows


def timing_registration_error(linear_speed_m_s: float, angular_speed_rad_s: float,
                              timing_uncertainty_s: float) -> tuple[float,float]:
    v,omega,dt=map(float,(linear_speed_m_s,angular_speed_rad_s,timing_uncertainty_s))
    if not all(map(math.isfinite,(v,omega,dt))) or min(v,omega,dt)<0:
        raise ValueError("speed and time uncertainty must be finite and non-negative")
    return v*dt,omega*dt
