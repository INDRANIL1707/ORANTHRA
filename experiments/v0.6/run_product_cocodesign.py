#!/usr/bin/env python3
"""Run deterministic product-level architecture budget sweeps; all inputs are assumptions."""
from __future__ import annotations
import csv, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hardware.models.product_cocodesign import profile_budget, raw_image_rate_bps, raw_biosignal_rate_bps, link_capacity_bps
source=ROOT/'docs/product/PRODUCT_PROFILES_v0.6.json'
data=json.loads(source.read_text())
out=ROOT/'artifacts/v0.6'; out.mkdir(parents=True,exist_ok=True)
rows=[profile_budget(p,data['global_assumptions']) for p in data['profiles']]
with (out/'product_profile_budgets.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
link_rows=[]; A=data['global_assumptions']
for p in data['profiles']:
    d=p['display']; raw=raw_image_rate_bps(d['width_px_per_eye'],d['height_px_per_eye'],d['refresh_hz'],d['bits_per_pixel'],d['eyes'])
    link_rows.append({'profile_id':p['profile_id'],'link':'display_host_to_display_engine','direction':'host_to_display','raw_gbps':raw/1e9,'capacity_estimate_gbps':link_capacity_bps(raw,A['transport_overhead_fraction'],A['target_link_utilization_fraction'])/1e9,'assumptions':'active pixels only; excludes blanking/encoding/protocol'})
    for field,direction in [('cameras','sensor_to_isp'),('eye_cameras','sensor_to_isp')]:
        for c in p.get(field,[]):
            raw=raw_image_rate_bps(c['width_px'],c['height_px'],c['fps'],c['bits_per_pixel'])
            link_rows.append({'profile_id':p['profile_id'],'link':c['name'],'direction':direction,'raw_gbps':raw/1e9,'capacity_estimate_gbps':link_capacity_bps(raw,A['transport_overhead_fraction'],A['target_link_utilization_fraction'])/1e9,'assumptions':'active pixels only; excludes compression/line timing/protocol; independent link unless design says otherwise'})
    b=p['biosignal']; raw=raw_biosignal_rate_bps(b['channels'],b['sample_rate_hz'],b['bits_per_sample'])
    link_rows.append({'profile_id':p['profile_id'],'link':'biosignal_AFE_to_controller','direction':'AFE_to_controller','raw_gbps':raw/1e9,'capacity_estimate_gbps':link_capacity_bps(raw,A['transport_overhead_fraction'],A['target_link_utilization_fraction'])/1e9,'assumptions':'raw sample rate; framing/metadata added by assumed overhead'})
with (out/'per_link_capacity.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(link_rows[0])); w.writeheader(); w.writerows(link_rows)
p1={r['profile_id']:r for r in rows}['P1_HOST_ASSISTED_MONO']; p2={r['profile_id']:r for r in rows}['P2_BINOCULAR_SPATIAL']
summary={
 'release':'ORANTHRA-Hardware-RnD-v0.6.0','experiment_id':'EXP-V06-PRODUCT-CO-DESIGN-001','evidence_class':'derived_from_design_assumptions','status':'PASS','architecture_closure_status':'NOT_CLOSED_OWNER_DECISION_REQUIRED',
 'source':'docs/product/PRODUCT_PROFILES_v0.6.json','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'assumptions':A,
 'checks':{'bench_reference_has_no_onboard_battery_runtime':rows[0]['runtime_h_estimated'] is None,'display_capacity_estimate_exceeds_raw_active_payload_for_each_profile':all(r['display_capacity_estimate_gbps']>=r['display_raw_total_gbps'] for r in rows),'monocular_latency_overrun_is_detected':p1['latency_margin_ms_assumed']<0,'binocular_latency_allocations_fit_provisional_budget':p2['latency_margin_ms_assumed']>=0,'wearable_profiles_expose_mass_and_runtime_conflict':all(r['battery_wh_required_for_target_runtime_estimated']>r['battery_wh_assumed'] and r['mass_target_excess_g_estimated']>0 for r in rows[1:]),'no_profiles_claim_measurement':all(r['evidence_class']=='derived_from_design_assumptions' and not r['latency_allocations_are_measured'] and not r['all_numeric_values_are_requirements'] for r in rows)},
 'interpretation':'PASS means the calculator and conflict-detection assertions ran correctly. It does not mean P1/P2 satisfy product requirements. Power values are assumed rail loads, pack energy density is assumed, link estimates are not tested PHY rates and latency allocations are not measured.'
}
if not all(summary['checks'].values()): summary['status']='FAIL'
(out/'experiment_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({'status':summary['status'],'rows':len(rows),'checks':summary['checks']},indent=2))
if summary['status']!='PASS': raise SystemExit(1)
