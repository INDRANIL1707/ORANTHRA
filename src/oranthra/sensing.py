"""Active-transduction reference policy: activate optional sensing under hard budgets."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
from typing import Sequence


class SensingAction(str,Enum):
    ACTIVATE="activate"; IDLE="idle"; DEFER="defer"


@dataclass(frozen=True)
class SensorCandidate:
    sensor_id:str
    modality:str
    available:bool
    expected_information_gain_bits:float
    power_mw:float
    active_duration_ms:float
    activation_energy_mj:float
    latency_ms:float
    privacy_cost:float
    quality_estimate:float
    local_only:bool=True

    def __post_init__(self):
        if not self.sensor_id.strip() or not self.modality.strip(): raise ValueError("sensor identity required")
        for n in ("expected_information_gain_bits","power_mw","active_duration_ms","activation_energy_mj","latency_ms","privacy_cost","quality_estimate"):
            x=getattr(self,n)
            if not math.isfinite(x) or x < 0: raise ValueError(f"invalid {n}")
        if self.quality_estimate > 1: raise ValueError("quality must be <= 1")


@dataclass(frozen=True)
class SensingBudget:
    uncertainty:float
    activation_threshold:float
    deadline_ms:float
    energy_budget_mj:float
    privacy_budget:float
    minimum_quality:float=0.5
    require_local:bool=False

    def __post_init__(self):
        for n in ("uncertainty","activation_threshold","minimum_quality"):
            x=getattr(self,n)
            if not math.isfinite(x) or not 0 <= x <= 1: raise ValueError(f"{n} must be in [0,1]")
        for n in ("deadline_ms","energy_budget_mj","privacy_budget"):
            x=getattr(self,n)
            if not math.isfinite(x) or x < 0: raise ValueError(f"invalid {n}")


@dataclass(frozen=True)
class SensingDecision:
    action:SensingAction
    sensor_id:str|None
    reason:str
    expected_information_gain_bits:float
    estimated_energy_mj:float
    estimated_latency_ms:float
    rejected:tuple[tuple[str,str],...]
    policy_version:str="active-transduction-reference-v0.1"


def select_transduction(budget:SensingBudget,candidates:Sequence[SensorCandidate])->SensingDecision:
    """Select one optional sensor. Information gain is an estimate, not measured MI."""
    if budget.uncertainty < budget.activation_threshold:
        return SensingDecision(SensingAction.IDLE,None,"uncertainty below activation threshold",0.0,0.0,0.0,())
    eligible=[]; rejected=[]
    for s in candidates:
        energy=s.activation_energy_mj+s.power_mw*s.active_duration_ms/1000.0
        reason=None
        if not s.available: reason="unavailable"
        elif s.quality_estimate < budget.minimum_quality: reason="quality_below_threshold"
        elif s.latency_ms > budget.deadline_ms: reason="deadline_missed"
        elif energy > budget.energy_budget_mj: reason="energy_budget_exceeded"
        elif s.privacy_cost > budget.privacy_budget: reason="privacy_budget_exceeded"
        elif budget.require_local and not s.local_only: reason="local_processing_required"
        elif s.expected_information_gain_bits <= 0: reason="no_expected_information_gain"
        if reason: rejected.append((s.sensor_id,reason)); continue
        score=s.expected_information_gain_bits/(energy+0.01)
        score=score/(1.0+s.latency_ms/max(budget.deadline_ms,1.0)+s.privacy_cost)
        eligible.append((score,s,energy))
    if not eligible:
        return SensingDecision(SensingAction.DEFER,None,"uncertainty requires more evidence but no sensor meets hard budgets",0.0,0.0,0.0,tuple(sorted(rejected)))
    _,sensor,energy=max(eligible,key=lambda x:(x[0],x[1].sensor_id))
    return SensingDecision(SensingAction.ACTIVATE,sensor.sensor_id,"selected by information-gain efficiency under hard budgets",sensor.expected_information_gain_bits,energy,sensor.latency_ms,tuple(sorted(rejected)))
