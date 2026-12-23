#!/usr/bin/env python3
"""Scenario sensitivity for ORANTHRA product co-design; not physical prediction."""
from __future__ import annotations
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hardware.models.product_cocodesign import battery_runtime_h, battery_required_wh, link_capacity_bps, raw_image_rate_bps

profiles = json.loads((ROOT / 'docs/product/PRODUCT_PROFILES_v0.6.json').read_text())
A = profiles['global_assumptions']
OUT = ROOT / 'artifacts/v0.6'; OUT.mkdir(parents=True, exist_ok=True)
VIS = ROOT / 'sim/visuals'; VIS.mkdir(parents=True, exist_ok=True)

power_multipliers = [0.5, 0.65, 0.8, 1.0, 1.2, 1.4]
battery_wh_values = [4, 6, 8, 10, 12, 16, 20, 24, 30, 36]
specific_energy_values = [160, 220, 280]
run_rows = []
for p in profiles['profiles'][1:]:
    rail_w_nominal = sum(float(v) for v in p['power_w_at_rails'].values())
    mass = p['declared_mass_g']; base_mass_g = sum(float(v) for k, v in mass.items() if k != 'battery_pack')
    for mult in power_multipliers:
        for e_wh in battery_wh_values:
            runtime = battery_runtime_h(e_wh, rail_w_nominal * mult, A['battery_usable_fraction'], A['dc_dc_efficiency_fraction'])
            required_wh = battery_required_wh(p['target_runtime_h'], rail_w_nominal * mult, A['battery_usable_fraction'], A['dc_dc_efficiency_fraction'])
            for spec in specific_energy_values:
                pack_mass_g = required_wh / spec * 1000
                run_rows.append({
                    'profile_id': p['profile_id'], 'rail_load_multiplier': mult,
                    'rail_load_w_assumed': rail_w_nominal * mult, 'battery_capacity_wh_scenario': e_wh,
                    'battery_runtime_h_estimated': runtime, 'target_runtime_h_assumed': p['target_runtime_h'],
                    'pack_specific_energy_wh_per_kg_scenario': spec,
                    'battery_mass_g_for_target_runtime_estimated': pack_mass_g,
                    'non_battery_mass_g_assumed': base_mass_g,
                    'total_mass_g_for_target_runtime_estimated': base_mass_g + pack_mass_g,
                    'target_mass_g_assumed': p['target_mass_g'],
                    'mass_target_excess_g_estimated': base_mass_g + pack_mass_g - float(p['target_mass_g']),
                    'evidence_class': 'derived_from_scenario_assumptions',
                    'not_measurement': True,
                })
with (OUT/'power_runtime_sweep.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(run_rows[0])); w.writeheader(); w.writerows(run_rows)

link_rows = []
for p in profiles['profiles']:
    d = p['display']
    raw = raw_image_rate_bps(d['width_px_per_eye'], d['height_px_per_eye'], d['refresh_hz'], d['bits_per_pixel'], d['eyes'])
    for ov in [0.10, 0.20, 0.30, 0.40]:
        for util in [0.50, 0.60, 0.70, 0.80]:
            link_rows.append({
                'profile_id': p['profile_id'], 'eyes': d['eyes'], 'width_px_per_eye': d['width_px_per_eye'],
                'height_px_per_eye': d['height_px_per_eye'], 'refresh_hz': d['refresh_hz'],
                'bits_per_pixel': d['bits_per_pixel'], 'active_raw_payload_gbps': raw/1e9,
                'overhead_fraction_scenario': ov, 'target_utilization_scenario': util,
                'capacity_estimate_gbps': link_capacity_bps(raw, ov, util)/1e9,
                'assumptions': 'active pixel arithmetic only; excludes unmodelled blanking, compression, link code and endpoint limits',
                'evidence_class': 'derived_from_scenario_assumptions',
            })
with (OUT/'link_capacity_sensitivity_v0.6.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(link_rows[0])); w.writeheader(); w.writerows(link_rows)

import matplotlib.pyplot as plt
for pid, filename, title in [
    ('P1_HOST_ASSISTED_MONO','power_runtime_sweep_p1_v0.6.png','P1 Host-Assisted Mono — Battery Mass Sensitivity'),
    ('P2_BINOCULAR_SPATIAL','power_runtime_sweep_p2_v0.6.png','P2 Binocular — Battery Mass Sensitivity'),
]:
    fig, ax = plt.subplots(figsize=(10.8, 6.0), constrained_layout=True)
    for spec in specific_energy_values:
        xs, ys = [], []
        p = next(x for x in profiles['profiles'] if x['profile_id'] == pid)
        rail = sum(float(v) for v in p['power_w_at_rails'].values())
        for mult in power_multipliers:
            e_req = battery_required_wh(p['target_runtime_h'], rail*mult, A['battery_usable_fraction'], A['dc_dc_efficiency_fraction'])
            xs.append(mult); ys.append(e_req/spec*1000)
        ax.plot(xs, ys, marker='o', label=f'{spec} Wh/kg pack assumption')
    p = next(x for x in profiles['profiles'] if x['profile_id'] == pid)
    nonbattery = sum(float(v) for k,v in p['declared_mass_g'].items() if k != 'battery_pack')
    ax.axhline(float(p['target_mass_g'])-nonbattery, linestyle='--', color='black', label='Mass available for battery at target mass')
    ax.set_xlabel('Assumed rail-load multiplier')
    ax.set_ylabel('Estimated battery-pack mass for target runtime (g)')
    ax.set_title(title + '\nDerived scenario only; pack/enclosure/ageing and physical measurement excluded')
    ax.grid(alpha=.25); ax.legend(fontsize=8)
    fig.savefig(VIS/filename, dpi=180, bbox_inches='tight'); plt.close(fig)

fig, ax = plt.subplots(figsize=(10.8, 6.0), constrained_layout=True)
for p in profiles['profiles']:
    d = p['display']; raw = raw_image_rate_bps(d['width_px_per_eye'], d['height_px_per_eye'], d['refresh_hz'], d['bits_per_pixel'], d['eyes'])/1e9
    vals = [raw*(1+ov)/u for ov,u in [(0.1,0.8),(0.2,0.7),(0.3,0.6),(0.4,0.5)]]
    ax.plot(range(len(vals)), vals, marker='o', label=p['profile_id'])
ax.set_xticks(range(4), ['10% ovh / 80% use','20% / 70%','30% / 60%','40% / 50%'])
ax.set_ylabel('Capacity estimate (Gb/s)')
ax.set_title('Display-link active-pixel sizing sensitivity\nNot a PHY selection or measured link rate')
ax.grid(alpha=.25); ax.legend(fontsize=8)
fig.savefig(VIS/'display_link_capacity_sensitivity_v0.6.png', dpi=180, bbox_inches='tight'); plt.close(fig)

summary = {
    'experiment_id': 'EXP-V06-SENSITIVITY-001',
    'status': 'PASS',
    'evidence_class': 'derived_from_scenario_assumptions',
    'power_multipliers': power_multipliers,
    'battery_capacities_wh': battery_wh_values,
    'pack_specific_energy_wh_per_kg': specific_energy_values,
    'sweep_rows_power_runtime': len(run_rows),
    'sweep_rows_link_capacity': len(link_rows),
    'physical_measurements_performed': False,
    'interpretation': 'The sweep maps sensitivity only. It does not predict device runtime, link capability or final mass; replace assumptions with measured component/pack data and an approved duty cycle.'
}
(OUT/'sensitivity_sweep_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
print(json.dumps(summary, indent=2))
