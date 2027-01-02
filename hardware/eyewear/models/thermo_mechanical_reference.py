"""Reduced-order thermo-mechanical / eye-plane registration screens."""
from __future__ import annotations
import math
import numpy as np


def thermal_curvature(span_m: float, thickness_m: float,
                      cte_per_k: float, through_thickness_delta_k: float) -> tuple[float,float,float]:
    """Return curvature, shallow-arc sag and end rotation for a uniform gradient."""
    L,t=float(span_m),float(thickness_m); alpha=float(cte_per_k); dT=float(through_thickness_delta_k)
    if not all(math.isfinite(x) for x in (L,t,alpha,dT)) or L<=0 or t<=0 or alpha<0:
        raise ValueError("invalid thermal curvature inputs")
    k=alpha*dT/t
    return k,k*L*L/8,k*L/2


def cantilever_tip_response(force_n: float, span_m: float, modulus_pa: float,
                            width_m: float, thickness_m: float) -> tuple[float,float]:
    F,L,E,b,t=map(float,(force_n,span_m,modulus_pa,width_m,thickness_m))
    if not all(math.isfinite(x) for x in (F,L,E,b,t)) or L<=0 or E<=0 or b<=0 or t<=0:
        raise ValueError("invalid cantilever parameters")
    I=b*t**3/12
    return F*L**3/(3*E*I),F*L**2/(2*E*I)


def eye_plane_error(lateral_shift_m: float, frame_rotation_rad: float, eye_relief_m: float,
                    timing_uncertainty_s: float=0.0, angular_velocity_rad_s: float=0.0,
                    linear_velocity_m_s: float=0.0) -> dict[str,float]:
    x,phi,z,dt,omega,v=map(float,(lateral_shift_m,frame_rotation_rad,eye_relief_m,
                                  timing_uncertainty_s,angular_velocity_rad_s,linear_velocity_m_s))
    if not all(math.isfinite(q) for q in (x,phi,z,dt,omega,v)) or z<=0 or min(dt,omega,v)<0:
        raise ValueError("invalid registration inputs")
    spatial=abs(x/z+phi); temporal=omega*dt
    return {"spatial_angular_error_rad":spatial,"temporal_angular_error_rad":temporal,
            "temporal_translation_error_m":v*dt,
            "conservative_sum_angular_error_rad":spatial+temporal}


def propagate_covariance(jacobian, covariance) -> np.ndarray:
    J=np.asarray(jacobian,dtype=float); S=np.asarray(covariance,dtype=float)
    if J.ndim!=2 or S.ndim!=2 or S.shape[0]!=S.shape[1] or J.shape[1]!=S.shape[0]:
        raise ValueError("incompatible Jacobian/covariance")
    if not np.all(np.isfinite(J)) or not np.all(np.isfinite(S)) or not np.allclose(S,S.T,atol=1e-10):
        raise ValueError("non-finite or asymmetric covariance input")
    if np.min(np.linalg.eigvalsh(S)) < -1e-10: raise ValueError("covariance must be PSD")
    out=J@S@J.T
    return .5*(out+out.T)
