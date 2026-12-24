"""Local Jacobian/Fisher-information screens; not a calibrated eye tracker."""
from __future__ import annotations
import math
import numpy as np


def local_observability(sensitivity,measurement_std,*,rcond=1e-10):
    J=np.asarray(sensitivity,dtype=np.float64); sigma=np.asarray(measurement_std,dtype=np.float64); rcond=float(rcond)
    if J.ndim!=2 or min(J.shape)<1 or not np.all(np.isfinite(J)): raise ValueError("sensitivity must be finite 2D")
    if sigma.shape!=(J.shape[0],) or not np.all(np.isfinite(sigma)) or np.any(sigma<=0): raise ValueError("measurement std must be finite and positive")
    if not math.isfinite(rcond) or not 0<rcond<1: raise ValueError("rcond must lie in (0,1)")
    Jw=J/sigma[:,None]; singular=np.linalg.svd(Jw,compute_uv=False); threshold=(singular[0]*rcond) if len(singular) else 0
    rank=int(np.sum(singular>threshold)); n=J.shape[1]
    cond=float(singular[0]/singular[-1]) if len(singular)>=n and singular[-1]>threshold else math.inf
    fisher=Jw.T@Jw; covariance=np.linalg.pinv(fisher,rcond=rcond)
    return {"rank":rank,"state_dimension":n,"locally_full_column_rank":rank==n,"singular_values":singular,
            "condition_number":cond,"fisher_information":fisher,"covariance_lower_bound":covariance if rank==n else None,
            "weighted_sensitivity":Jw}
