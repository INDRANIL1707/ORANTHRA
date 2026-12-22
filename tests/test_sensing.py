import pytest
from oranthra.sensing import *
def c(cid,**kw):
 d=dict(modality="ultrasound_amode",available=True,expected_information_gain_bits=2.0,power_mw=20.0,active_duration_ms=100.0,activation_energy_mj=0.2,latency_ms=20.0,privacy_cost=0.1,quality_estimate=0.9,local_only=True); d.update(kw)
 return SensorCandidate(cid,**d)
def b(**kw):
 d=dict(uncertainty=0.8,activation_threshold=0.5,deadline_ms=100.0,energy_budget_mj=5.0,privacy_budget=0.5,minimum_quality=0.7,require_local=True); d.update(kw)
 return SensingBudget(**d)
def test_active_transduction_selects_feasible_sensor():
 d=select_transduction(b(),[c("fmg",expected_information_gain_bits=0.8,power_mw=5),c("ultrasound")])
 assert d.action is SensingAction.ACTIVATE and d.sensor_id=="ultrasound" and d.estimated_energy_mj==pytest.approx(2.2)
def test_low_uncertainty_keeps_optional_sensor_idle():
 assert select_transduction(b(uncertainty=0.1),[c("us")]).action is SensingAction.IDLE
def test_hard_budgets_reject_privacy_energy_latency_quality_and_remote():
 d=select_transduction(b(),[c("camera",privacy_cost=0.9),c("hot",power_mw=100,active_duration_ms=100,activation_energy_mj=1),c("late",latency_ms=200),c("weak",quality_estimate=0.2),c("remote",local_only=False)])
 assert d.action is SensingAction.DEFER and len(d.rejected)==5
def test_zero_gain_does_not_activate():
 d=select_transduction(b(),[c("empty",expected_information_gain_bits=0)])
 assert d.action is SensingAction.DEFER
def test_nan_and_invalid_budget_rejected():
 with pytest.raises(ValueError): c("bad",latency_ms=float("nan"))
 with pytest.raises(ValueError): b(uncertainty=float("inf"))
