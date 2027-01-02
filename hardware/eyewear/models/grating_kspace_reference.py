"""Scalar 1D grating momentum/TIR screening; not RCWA, FDTD or a 2D guide model."""
from __future__ import annotations
import math
import numpy as np


def normalized_k(theta_incident_deg: float, wavelength_um: float,
                 period_um: float, order: int=1, incident_index: float=1.0) -> float:
    values=(theta_incident_deg,wavelength_um,period_um,incident_index)
    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError("all optical inputs must be finite")
    if wavelength_um<=0 or period_um<=0 or incident_index<=0:
        raise ValueError("wavelength, period and incident index must be positive")
    if abs(theta_incident_deg)>=90:
        raise ValueError("incident angle must be in (-90,90) degrees")
    if isinstance(order,bool) or int(order)!=order:
        raise ValueError("diffraction order must be integer")
    return incident_index*math.sin(math.radians(theta_incident_deg))+int(order)*wavelength_um/period_um


def guided_mask(theta_incident_deg: np.ndarray, wavelength_um: float, period_um: float,
                n_core: float, n_clad: float, order: int=1,
                incident_index: float=1.0) -> np.ndarray:
    if not (math.isfinite(n_core) and math.isfinite(n_clad) and n_core>n_clad>0):
        raise ValueError("indices must satisfy n_core > n_clad > 0")
    theta=np.asarray(theta_incident_deg,dtype=float)
    if not np.all(np.isfinite(theta)) or np.any(np.abs(theta)>=90):
        raise ValueError("angles must be finite and in (-90,90) degrees")
    q=incident_index*np.sin(np.deg2rad(theta))+int(order)*wavelength_um/period_um
    return (np.abs(q)>n_clad)&(np.abs(q)<n_core)


def first_order_angular_screen(n_core: float,n_clad: float,incident_index: float=1.0) -> float:
    """Necessary scalar angular-width screen, returned in degrees."""
    n_core=float(n_core); n_clad=float(n_clad); n_in=float(incident_index)
    if not (math.isfinite(n_core) and math.isfinite(n_clad) and math.isfinite(n_in)
            and n_core>n_clad>0 and n_in>0):
        raise ValueError("invalid refractive indices")
    arg=(n_core-n_clad)/(2*n_in)
    if arg>1: return 180.0
    return 2*math.degrees(math.asin(arg))
