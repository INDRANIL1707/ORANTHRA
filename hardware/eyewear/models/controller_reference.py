"""Reference-only OS-to-ODE request assessment. Never drives hardware."""
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Mapping

class Decision(str, Enum):
    ALLOW="ALLOW"
    DEGRADE="DEGRADE"
    SUPPRESS="SUPPRESS"
    SAFE_OFF="SAFE_OFF"

@dataclass(frozen=True)
class Interlock:
    watchdog_ok: bool
    driver_ok: bool
    monitor_ok: bool
    thermal_ok: bool
    calibration_valid: bool
    calibration_epoch: str
    profile_authorized: bool
    command_fresh: bool
    fault_latched: bool

@dataclass(frozen=True)
class Assessment:
    decision: Decision
    selected_mode: str | None
    reason: str
    source_enable_permitted: bool

def assess(request: Mapping, now_ns: int, state: Interlock,
           supported_modes: Iterable[str]) -> Assessment:
    """Check interlocks, freshness, capability and calibration.

    A return of ALLOW is only a reference assessment. The independent local
    source driver/interlock must still enforce the physical safe state.
    """
    physical_ok=(state.watchdog_ok and state.driver_ok and state.monitor_ok
                 and state.thermal_ok and not state.fault_latched)
    if not physical_ok:
        return Assessment(Decision.SAFE_OFF,None,"independent interlock unhealthy",False)
    if not state.command_fresh or not state.profile_authorized:
        return Assessment(Decision.SUPPRESS,None,"stale or unauthorized request",False)
    try:
        created=int(request["created_at_ns"]); expiry=int(request["expires_at_ns"])
        mode=str(request["requested_mode"]); epoch=str(request["calibration_epoch"])
        fallback=str(request.get("fallback","suppress"))
    except (KeyError,TypeError,ValueError):
        return Assessment(Decision.SUPPRESS,None,"invalid request fields",False)
    if created<0 or expiry<=created or now_ns<created or now_ns>=expiry:
        return Assessment(Decision.SUPPRESS,None,"outside monotonic validity interval",False)
    modes=set(supported_modes)
    if mode not in modes or not epoch:
        return Assessment(Decision.SUPPRESS,None,"unsupported mode or missing calibration epoch",False)
    calibrated=state.calibration_valid and state.calibration_epoch==epoch
    if mode=="world_locked" and not calibrated:
        if fallback=="head_locked" and "head_locked" in modes:
            return Assessment(Decision.DEGRADE,"head_locked","world calibration invalid; explicit fallback",True)
        return Assessment(Decision.SUPPRESS,None,"world-locked requires valid calibration",False)
    if not calibrated and mode in {"eye_referenced","world_locked"}:
        return Assessment(Decision.SUPPRESS,None,"selected mode requires valid calibration",False)
    return Assessment(Decision.ALLOW,mode,"reference gates passed; hardware gate remains required",True)
