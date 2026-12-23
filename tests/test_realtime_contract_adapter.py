import pytest
from hardware.models.realtime_contract_adapter import evaluate_contract_rate_screen

def minimal_contract():
    return {
        "schema_version":"0.6.2","contract_id":"OR-RT-ADAPTER-TEST","profile_id":"P0_BENCH_REFERENCE","timebase":{},
        "resources":[{"resource_id":"cpu0","domain":"CPU","capacity_model":{"quantity":1000000,"unit":"ns_per_window","window_ns":1000000,"operating_corner":"synthetic-test-corner"},"evidence_class":"ANALYTICAL_BOUND","evidence_ref":"synthetic-capacity-fixture","reserved_headroom_fraction":0.1,"fixed_overhead_per_second":10000000,"interference_allowance_per_second":20000000}],
        "independent_safety_functions":[],
        "tasks":[{"task_id":"CAMERA_TRACK","function":"camera tracking","criticality":"CAPTURE_DEADLINE","optional":False,"release":{"kind":"PERIODIC","period_ns":10000000},"deadline_ns":8000000,"execution_bound":{"quantity_ns":2000000,"evidence_class":"MEASURED","operating_corner":"synthetic-test-corner","artifact_ref":"synthetic-execution-fixture"},"preemption":"PREEMPTIBLE","resource_demands":[{"resource_id":"cpu0","quantity":2000000,"unit":"ns_per_release","evidence_class":"MEASURED","artifact_ref":"synthetic-demand-fixture"}],"late_policy":"DROP_STALE"}],
        "precedence_edges":[],"admission_policy":{"policy_id":"test","admission_is_conjunctive":True,"unbounded_queues_allowed":False,"on_resource_overload":"REJECT_OPTIONAL","on_unknown_side_effect":"RECONCILE_BEFORE_RETRY","reserve_fraction":0.15},"degradation_modes":["QUALIFIED_FULL","DEGRADED","SAFE_LOCAL"],
    }

def test_periodic_contract_and_global_reserve():
    r=evaluate_contract_rate_screen(minimal_contract())
    assert r["screen_status"]=="RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE"
    row=r["rate_screen"]["resource_results"][0]
    assert row["capacity_per_second"]==pytest.approx(1e9)
    assert row["reserved_fraction"]==pytest.approx(.15)
    assert row["offered_demand_per_second"]==pytest.approx(2e8)

def test_sporadic_min_interarrival():
    c=minimal_contract(); c["tasks"][0]["release"]={"kind":"SPORADIC","min_interarrival_ns":20000000}
    assert evaluate_contract_rate_screen(c)["rate_screen"]["resource_results"][0]["offered_demand_per_second"]==pytest.approx(1e8)

def test_event_release_min_interarrival():
    c=minimal_contract(); c["tasks"][0]["release"]={"kind":"EVENT_TRIGGERED","event_source":"camera_irq","min_interarrival_ns":5000000}
    assert evaluate_contract_rate_screen(c)["rate_screen"]["resource_results"][0]["offered_demand_per_second"]==pytest.approx(4e8)

def test_bytes_per_second_mapping():
    c=minimal_contract(); c["resources"][0].update({"domain":"NETWORK_LINK","capacity_model":{"quantity":1e7,"unit":"bytes_per_second","operating_corner":"link-test"}})
    c["tasks"][0]["resource_demands"][0].update({"quantity":1e6,"unit":"bytes_per_second"})
    row=evaluate_contract_rate_screen(c)["rate_screen"]["resource_results"][0]
    assert row["rate_unit"]=="bytes/s" and row["offered_demand_per_second"]==pytest.approx(1e6)

def test_milliwatts_integrated_per_release():
    c=minimal_contract(); c["resources"][0].update({"domain":"POWER_RAIL","capacity_model":{"quantity":1500,"unit":"milliwatts","operating_corner":"power-test"},"fixed_overhead_per_second":100,"interference_allowance_per_second":100})
    c["tasks"][0]["resource_demands"][0].update({"quantity":400,"unit":"milliwatts"})
    row=evaluate_contract_rate_screen(c)["rate_screen"]["resource_results"][0]
    assert row["rate_unit"]=="mW_s/s" and row["offered_demand_per_second"]==pytest.approx(400)

def test_thermal_zone_partial_not_additive():
    c=minimal_contract(); c["resources"].append({"resource_id":"frame-hotspot","domain":"THERMAL_ZONE","capacity_model":{"quantity":42,"unit":"degrees_celsius","operating_corner":"thermal-test"},"evidence_class":"ASSUMED","evidence_ref":"synthetic","reserved_headroom_fraction":0,"fixed_overhead_per_second":0,"interference_allowance_per_second":0})
    c["tasks"][0]["resource_demands"].append({"resource_id":"frame-hotspot","quantity":42,"unit":"milliwatts","evidence_class":"ASSUMED"})
    r=evaluate_contract_rate_screen(c)
    assert r["screen_status"]=="PARTIAL_RATE_SCREEN" and r["rate_status"]=="RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE"
    assert not r["all_contract_resources_modeled"]

def test_all_thermal_returns_partial():
    c=minimal_contract(); c["resources"]=[{"resource_id":"frame-hotspot","domain":"THERMAL_ZONE","capacity_model":{"quantity":42,"unit":"degrees_celsius","operating_corner":"thermal-test"},"evidence_class":"ASSUMED","evidence_ref":"synthetic","reserved_headroom_fraction":0,"fixed_overhead_per_second":0,"interference_allowance_per_second":0}]
    c["tasks"][0]["resource_demands"]=[{"resource_id":"frame-hotspot","quantity":42,"unit":"milliwatts","evidence_class":"ASSUMED"}]
    r=evaluate_contract_rate_screen(c)
    assert r["screen_status"]=="PARTIAL_RATE_SCREEN" and r["rate_status"]=="NOT_MODELED_RESOURCE"
    assert r["rate_screen"]["resource_results"]==[]

def test_missing_resource_is_not_modeled():
    c=minimal_contract(); c["tasks"][0]["resource_demands"][0]["resource_id"]="missing-dsp"
    r=evaluate_contract_rate_screen(c)
    assert r["rate_status"]=="NOT_MODELED_RESOURCE" and not r["all_contract_resources_modeled"]

def test_domain_unit_mismatch_fails_closed():
    c=minimal_contract(); c["tasks"][0]["resource_demands"][0]["unit"]="bytes_per_release"
    with pytest.raises(ValueError,match="not compatible"): evaluate_contract_rate_screen(c)

def test_wrong_version_rejected():
    c=minimal_contract(); c["schema_version"]="0.7.0"
    with pytest.raises(ValueError,match="schema_version"): evaluate_contract_rate_screen(c)

def test_deadline_and_precedence_not_performed():
    r=evaluate_contract_rate_screen(minimal_contract())
    assert "deadline and response-time analysis" in r["non_rate_analyses_not_performed"]
    assert "precedence and synchronization analysis" in r["non_rate_analyses_not_performed"]

def test_assumed_capacity_downgrades_evidence():
    c=minimal_contract(); c["resources"][0]["evidence_class"]="ASSUMED"
    assert evaluate_contract_rate_screen(c)["rate_status"]=="CONDITIONAL_RATE_FEASIBLE_ASSUMPTIONS"

def test_unknown_release_rejected():
    c=minimal_contract(); c["tasks"][0]["release"]={"kind":"ASYNC"}
    with pytest.raises(ValueError,match="unsupported"): evaluate_contract_rate_screen(c)

def test_event_source_required():
    c=minimal_contract(); c["tasks"][0]["release"]={"kind":"EVENT_TRIGGERED","min_interarrival_ns":1000}
    with pytest.raises(ValueError,match="event_source"): evaluate_contract_rate_screen(c)

def test_rate_screen_declares_unperformed_analyses():
    r=evaluate_contract_rate_screen(minimal_contract())
    assert "thermal dynamics, temperature limits and throttling" in r["non_rate_analyses_not_performed"]
