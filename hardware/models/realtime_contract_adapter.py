"""Adapter from v0.6.2 workload contracts to the sustained-rate screen.

Thermal state, deadlines, burst/queue behaviour and safety are not collapsed into
an additive resource-rate calculation.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .realtime_admission import ResourceDemand, ResourceEnvelope, WorkloadTask, evaluate_rate_envelope

CAPACITY_UNITS = {"ns_per_window":"ns","jobs_per_second":"jobs","bytes_per_second":"bytes","bytes_per_window":"bytes","milliwatts":"mW_s","degrees_celsius":None,"frames_per_second":"frames"}
DOMAIN_CAPACITY_UNITS = {
 "CPU":{"ns_per_window","jobs_per_second"},"GPU":{"ns_per_window","jobs_per_second"},"NPU":{"ns_per_window","jobs_per_second"},"DSP":{"ns_per_window","jobs_per_second"},
 "DMA":{"ns_per_window","bytes_per_window","bytes_per_second","jobs_per_second"},"MEMORY_BANDWIDTH":{"bytes_per_window","bytes_per_second"},"NETWORK_LINK":{"bytes_per_window","bytes_per_second"},
 "DISPLAY_SCANOUT":{"frames_per_second"},"POWER_RAIL":{"milliwatts"},"THERMAL_ZONE":{"degrees_celsius"},
}
DOMAIN_DEMAND_UNITS = {
 "CPU":{"ns_per_release","jobs_per_second"},"GPU":{"ns_per_release","jobs_per_second"},"NPU":{"ns_per_release","jobs_per_second"},"DSP":{"ns_per_release","jobs_per_second"},
 "DMA":{"ns_per_release","bytes_per_release","bytes_per_second","jobs_per_second"},"MEMORY_BANDWIDTH":{"bytes_per_release","bytes_per_second"},"NETWORK_LINK":{"bytes_per_release","bytes_per_second"},
 "DISPLAY_SCANOUT":{"frames_per_second"},"POWER_RAIL":{"milliwatts"},"THERMAL_ZONE":set(),
}
DEMAND_UNITS={"ns_per_release":"ns","bytes_per_release":"bytes","bytes_per_second":"bytes","milliwatts":"mW_s","frames_per_second":"frames","jobs_per_second":"jobs"}
NON_RATE_ANALYSES=(
 "deadline and response-time analysis","precedence and synchronization analysis","release jitter and burst/arrival-curve analysis",
 "queue stability, residence time and buffer sizing","preemption, blocking and accelerator interference",
 "clock uncertainty, AoI and time-coherent joins","thermal dynamics, temperature limits and throttling",
 "power transient and energy-per-task analysis","independent safety functions and hardware interlocks",
)

def _object(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping): raise ValueError(f"{path} must be an object")
    return value

def _number(value: Any, path: str, *, zero: bool=False) -> float:
    if isinstance(value,bool): raise ValueError(f"{path} must be a finite number")
    try: result=float(value)
    except (TypeError,ValueError) as exc: raise ValueError(f"{path} must be a finite number") from exc
    if result!=result or result in (float("inf"),float("-inf")): raise ValueError(f"{path} must be finite")
    if result<0 or (result==0 and not zero): raise ValueError(f"{path} must be {'non-negative' if zero else 'positive'}")
    return result

def _interval_s(task: Mapping[str,Any]) -> float:
    release=_object(task.get("release"),f"task {task.get('task_id')}.release")
    kind=release.get("kind")
    raw=release.get("period_ns") if kind=="PERIODIC" else release.get("min_interarrival_ns") if kind in {"SPORADIC","EVENT_TRIGGERED"} else None
    if raw is None: raise ValueError(f"unsupported or incomplete release kind {kind!r}")
    if kind=="EVENT_TRIGGERED" and not release.get("event_source"): raise ValueError("event-triggered release requires event_source")
    return _number(raw,"release interval")/1_000_000_000.0

def _capacity(resource: Mapping[str,Any]) -> tuple[str,float] | None:
    rid=str(resource.get("resource_id","")); domain=resource.get("domain")
    model=_object(resource.get("capacity_model"),f"resource {rid}.capacity_model")
    unit=model.get("unit")
    if unit not in DOMAIN_CAPACITY_UNITS.get(domain,set()): return None
    native=CAPACITY_UNITS.get(unit)
    if native is None: return None
    quantity=_number(model.get("quantity"),f"resource {rid} capacity")
    if unit in {"ns_per_window","bytes_per_window"}:
        window=_number(model.get("window_ns"),f"resource {rid} window_ns")
        quantity=quantity*1_000_000_000.0/window
    return native,quantity

def _demand(demand: Mapping[str,Any],interval: float,domain: str | None,task_id: str) -> tuple[float,str]:
    unit=demand.get("unit"); allowed=DOMAIN_DEMAND_UNITS.get(domain,set()) if domain is not None else set(DEMAND_UNITS)
    if unit not in allowed: raise ValueError(f"task {task_id} demand unit {unit!r} is not compatible with domain {domain!r}")
    amount=_number(demand.get("quantity"),f"task {task_id} demand quantity"); native=DEMAND_UNITS[unit]
    if unit in {"bytes_per_second","frames_per_second","jobs_per_second","milliwatts"}: amount*=interval
    return amount,native

def evaluate_contract_rate_screen(contract: Mapping[str,Any]) -> dict[str,Any]:
    """Evaluate only the additive sustained-rate portion of a schema-validated contract."""
    contract=_object(contract,"contract")
    if contract.get("schema_version")!="0.6.2": raise ValueError("only schema_version 0.6.2 is supported")
    resources,tasks=contract.get("resources"),contract.get("tasks")
    if not isinstance(resources,list) or not isinstance(tasks,list): raise ValueError("resources and tasks must be arrays")
    policy=_object(contract.get("admission_policy"),"admission_policy")
    global_reserve=_number(policy.get("reserve_fraction",0.0),"reserve_fraction",zero=True)
    if global_reserve>=1: raise ValueError("reserve_fraction must be less than 1")

    resource_map: dict[str,Mapping[str,Any]]={}; envelopes=[]; unmodeled=[]
    for index,raw in enumerate(resources):
        resource=_object(raw,f"resources[{index}]"); rid=str(resource.get("resource_id","")); domain=resource.get("domain")
        if not rid or rid in resource_map: raise ValueError(f"resource IDs must be non-empty and unique: {rid!r}")
        resource_map[rid]=resource
        if domain=="THERMAL_ZONE":
            unmodeled.append({"resource_id":rid,"domain":str(domain),"reason":"temperature is a state constraint, not an additive rate"})
            continue
        converted=_capacity(resource)
        if converted is None:
            unmodeled.append({"resource_id":rid,"domain":str(domain),"reason":"capacity unit/domain is unsupported by the additive-rate model"})
            continue
        native,capacity=converted
        reserve=max(global_reserve,_number(resource.get("reserved_headroom_fraction"),f"resource {rid} reserve",zero=True))
        if reserve>=1: raise ValueError(f"resource {rid} effective reserve must be less than 1")
        cm=_object(resource.get("capacity_model"),f"resource {rid}.capacity_model")
        envelopes.append(ResourceEnvelope(
            resource_id=rid,unit=native,capacity_per_second=capacity,reserved_fraction=reserve,
            fixed_overhead_per_second=_number(resource.get("fixed_overhead_per_second"),f"resource {rid} overhead",zero=True),
            interference_allowance_per_second=_number(resource.get("interference_allowance_per_second"),f"resource {rid} interference",zero=True),
            evidence_class=str(resource.get("evidence_class","")),operating_corner=str(cm.get("operating_corner","")),
        ))

    tasks_out=[]; task_ids=set()
    for index,raw in enumerate(tasks):
        task=_object(raw,f"tasks[{index}]"); tid=str(task.get("task_id",""))
        if not tid or tid in task_ids: raise ValueError(f"task IDs must be non-empty and unique: {tid!r}")
        task_ids.add(tid); interval=_interval_s(task); raw_demands=task.get("resource_demands")
        if not isinstance(raw_demands,list) or not raw_demands: raise ValueError(f"task {tid} must declare resource_demands")
        demands=[]
        for di,raw_demand in enumerate(raw_demands):
            d=_object(raw_demand,f"task {tid}.resource_demands[{di}]"); rid=str(d.get("resource_id",""))
            resource=resource_map.get(rid); domain=resource.get("domain") if resource is not None else None
            if domain=="THERMAL_ZONE": continue
            amount,native=_demand(d,interval,domain,tid)
            demands.append(ResourceDemand(rid,amount,native,str(d.get("evidence_class",""))))
        if demands:
            execution=_object(task.get("execution_bound"),f"task {tid}.execution_bound")
            tasks_out.append(WorkloadTask(
                task_id=tid,min_interarrival_s=interval,demands=tuple(demands),
                criticality=str(task.get("criticality","BEST_EFFORT")),optional=task.get("optional"),
                evidence_ref=execution.get("artifact_ref"),
            ))

    if not tasks_out and not envelopes:
        report={"status":"NOT_MODELED_RESOURCE","resource_results":[],"unmodeled_resources":[],"evidence_complete":False,"claims":["No additive resource domain was available."]}
        missing=[]
    else:
        report=evaluate_rate_envelope(tasks_out,envelopes).to_dict(); missing=report["unmodeled_resources"]
    for rid in missing:
        if not any(row["resource_id"]==rid for row in unmodeled):
            unmodeled.append({"resource_id":rid,"domain":"UNKNOWN","reason":"task demand has no matching resource envelope"})
    rate_status=report["status"]
    if rate_status=="OVERLOADED_RATE_ENVELOPE": screen_status="OVERLOADED_PARTIAL_RATE_SCREEN" if unmodeled else rate_status
    elif unmodeled: screen_status="PARTIAL_RATE_SCREEN"
    else: screen_status=rate_status
    return {
        "schema_version":"0.6.2","screen_status":screen_status,"rate_status":rate_status,"rate_screen":report,
        "unmodeled_resources":sorted(unmodeled,key=lambda row:row["resource_id"]),
        "all_contract_resources_modeled":not unmodeled,"non_rate_analyses_not_performed":list(NON_RATE_ANALYSES),
    }
