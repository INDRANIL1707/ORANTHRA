"""Parametric co-design arithmetic for ORANTHRA eyewear scenarios.

This is a deterministic accounting tool, not an optical simulator, thermal solver,
link-layer simulator, battery model, or product performance prediction. Inputs are
scenario assumptions. Outputs are derived estimates with units and evidence labels.
"""
from __future__ import annotations
import math
from typing import Any

EVIDENCE_CLASS = "derived_from_design_assumptions"

def _positive(value: float, name: str, *, allow_zero: bool = False) -> float:
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"{name} must be finite")
    if v < 0 or (v == 0 and not allow_zero):
        raise ValueError(f"{name} must be {'non-negative' if allow_zero else 'positive'}")
    return v

def raw_image_rate_bps(width_px: int, height_px: int, fps: float, bits_per_pixel: float, streams: int = 1) -> float:
    for v, n in [(width_px,"width_px"),(height_px,"height_px"),(fps,"fps"),(bits_per_pixel,"bits_per_pixel"),(streams,"streams")]:
        _positive(v, n)
    return float(width_px) * float(height_px) * float(fps) * float(bits_per_pixel) * float(streams)

def raw_biosignal_rate_bps(channels: int, sample_rate_hz: float, bits_per_sample: int) -> float:
    for v, n in [(channels,"channels"),(sample_rate_hz,"sample_rate_hz"),(bits_per_sample,"bits_per_sample")]:
        _positive(v, n)
    return float(channels) * float(sample_rate_hz) * float(bits_per_sample)

def link_capacity_bps(raw_rate_bps: float, overhead_fraction: float, target_utilization_fraction: float) -> float:
    _positive(raw_rate_bps,"raw_rate_bps",allow_zero=True)
    if not 0 <= overhead_fraction < 10:
        raise ValueError("overhead_fraction must be in [0,10); it is a ratio, not percent")
    if not 0 < target_utilization_fraction <= 1:
        raise ValueError("target_utilization_fraction must be in (0,1]")
    return float(raw_rate_bps) * (1.0 + float(overhead_fraction)) / float(target_utilization_fraction)

def battery_runtime_h(battery_wh: float, rail_load_w: float, usable_fraction: float, dc_dc_efficiency_fraction: float) -> float | None:
    _positive(battery_wh,"battery_wh",allow_zero=True)
    _positive(rail_load_w,"rail_load_w",allow_zero=True)
    for v,n in [(usable_fraction,"usable_fraction"),(dc_dc_efficiency_fraction,"dc_dc_efficiency_fraction")]:
        if not 0 < float(v) <= 1: raise ValueError(f"{n} must be in (0,1]")
    if rail_load_w == 0: return None
    return float(battery_wh) * float(usable_fraction) * float(dc_dc_efficiency_fraction) / float(rail_load_w)

def battery_required_wh(target_runtime_h: float, rail_load_w: float, usable_fraction: float, dc_dc_efficiency_fraction: float) -> float:
    _positive(target_runtime_h,"target_runtime_h")
    _positive(rail_load_w,"rail_load_w",allow_zero=True)
    if rail_load_w == 0: return 0.0
    for v,n in [(usable_fraction,"usable_fraction"),(dc_dc_efficiency_fraction,"dc_dc_efficiency_fraction")]:
        if not 0 < float(v) <= 1: raise ValueError(f"{n} must be in (0,1]")
    return float(target_runtime_h) * float(rail_load_w) / (float(usable_fraction)*float(dc_dc_efficiency_fraction))

def profile_budget(profile: dict[str, Any], assumptions: dict[str, Any]) -> dict[str, Any]:
    disp = profile["display"]
    displays_bps = raw_image_rate_bps(disp["width_px_per_eye"], disp["height_px_per_eye"], disp["refresh_hz"], disp["bits_per_pixel"], disp["eyes"])
    display_per_eye_bps = displays_bps / int(disp["eyes"])
    camera_rows=[]
    for camera in profile.get("cameras", []):
        rate = raw_image_rate_bps(camera["width_px"], camera["height_px"], camera["fps"], camera["bits_per_pixel"])
        camera_rows.append({"name":camera["name"],"raw_bps":rate,"link_capacity_bps":link_capacity_bps(rate, assumptions["transport_overhead_fraction"], assumptions["target_link_utilization_fraction"])})
    eye_rows=[]
    for camera in profile.get("eye_cameras", []):
        rate = raw_image_rate_bps(camera["width_px"], camera["height_px"], camera["fps"], camera["bits_per_pixel"])
        eye_rows.append({"name":camera["name"],"raw_bps":rate,"link_capacity_bps":link_capacity_bps(rate, assumptions["transport_overhead_fraction"], assumptions["target_link_utilization_fraction"])})
    bio_bps=raw_biosignal_rate_bps(profile["biosignal"]["channels"],profile["biosignal"]["sample_rate_hz"],profile["biosignal"]["bits_per_sample"])
    imu_bps=profile["imu"]["axes"] * profile["imu"]["sample_rate_hz"] * profile["imu"]["bits_per_sample"]
    power=profile["power_w_at_rails"]
    rail_load_w=sum(float(x) for x in power.values())
    input_power_w=rail_load_w / assumptions["dc_dc_efficiency_fraction"]
    runtime=None if float(profile["battery_wh"]) == 0 else battery_runtime_h(profile["battery_wh"],rail_load_w,assumptions["battery_usable_fraction"],assumptions["dc_dc_efficiency_fraction"])
    required_wh=battery_required_wh(profile["target_runtime_h"],rail_load_w,assumptions["battery_usable_fraction"],assumptions["dc_dc_efficiency_fraction"])
    specific_energy=float(assumptions["battery_pack_specific_energy_wh_per_kg"])
    required_battery_mass_g=required_wh/specific_energy*1000.0
    mass=profile["declared_mass_g"]
    declared_mass_g=sum(float(x) for x in mass.values())
    non_battery_mass_g=declared_mass_g-float(mass.get("battery_pack",0))
    runtime_mass_g=non_battery_mass_g+required_battery_mass_g
    latency_alloc=profile["display"].get("latency_allocations_ms",{})
    latency_total_ms=sum(float(x) for x in latency_alloc.values())
    latency_budget_ms=float(disp["critical_path_budget_ms"])
    return {
        "profile_id":profile["profile_id"],"profile_name":profile["name"],"evidence_class":EVIDENCE_CLASS,
        "display_raw_per_eye_gbps":display_per_eye_bps/1e9,"display_raw_total_gbps":displays_bps/1e9,
        "display_capacity_estimate_gbps":link_capacity_bps(displays_bps,assumptions["transport_overhead_fraction"],assumptions["target_link_utilization_fraction"])/1e9,
        "horizontal_ppd_per_eye":disp["width_px_per_eye"]/disp["horizontal_fov_deg"],"vertical_ppd_per_eye":disp["height_px_per_eye"]/disp["vertical_fov_deg"],
        "world_camera_raw_gbps":sum(x["raw_bps"] for x in camera_rows)/1e9,
        "world_camera_capacity_estimate_gbps_sum":sum(x["link_capacity_bps"] for x in camera_rows)/1e9,
        "eye_camera_raw_gbps":sum(x["raw_bps"] for x in eye_rows)/1e9,
        "eye_camera_capacity_estimate_gbps_sum":sum(x["link_capacity_bps"] for x in eye_rows)/1e9,
        "biosignal_raw_mbps":bio_bps/1e6,"imu_raw_mbps":imu_bps/1e6,
        "aggregate_raw_flows_gbps_not_a_single_bus":(displays_bps+sum(x["raw_bps"] for x in camera_rows)+sum(x["raw_bps"] for x in eye_rows)+bio_bps+imu_bps)/1e9,
        "rail_load_w_assumed":rail_load_w,"battery_input_power_w_estimated":input_power_w,
        "battery_wh_assumed":profile["battery_wh"],"runtime_h_estimated":runtime,
        "target_runtime_h":profile["target_runtime_h"],"battery_wh_required_for_target_runtime_estimated":required_wh,
        "battery_mass_g_required_for_target_runtime_estimated":required_battery_mass_g,
        "declared_mass_g_assumed":declared_mass_g,"non_battery_mass_g_assumed":non_battery_mass_g,
        "total_mass_g_for_target_runtime_estimated":runtime_mass_g,"target_mass_g":profile.get("target_mass_g"),
        "mass_target_excess_g_estimated":None if profile.get("target_mass_g") is None else runtime_mass_g-float(profile["target_mass_g"]),
        "latency_allocated_critical_path_ms":latency_total_ms,"latency_budget_ms":latency_budget_ms,
        "latency_margin_ms_assumed":latency_budget_ms-latency_total_ms,
        "latency_allocations_are_measured":False,"all_numeric_values_are_requirements":False
    }
