#!/usr/bin/env python3
"""Validate exploratory product profile schemas and basic semantic constraints."""
from __future__ import annotations
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
profile_path = ROOT / 'docs/product/PRODUCT_PROFILES_v0.6.json'
schema_path = ROOT / 'hardware/schemas/product_profiles.v0.6.schema.json'
report_path = ROOT / 'artifacts/v0.6/profile_validation.json'

def main() -> int:
    profiles = json.loads(profile_path.read_text(encoding='utf-8'))
    schema = json.loads(schema_path.read_text(encoding='utf-8'))
    import jsonschema
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(profiles), key=lambda e: list(e.path))
    semantic = []
    ids = [p['profile_id'] for p in profiles.get('profiles', [])]
    if len(ids) != len(set(ids)):
        semantic.append('profile_id values are not unique')
    for p in profiles.get('profiles', []):
        if not p['display']['latency_allocations_ms']:
            semantic.append(f"{p['profile_id']}: no latency allocations")
        if not p['power_w_at_rails']:
            semantic.append(f"{p['profile_id']}: no power entries")
        if p.get('target_mass_g') is None and p.get('profile_id') != 'P0_BENCH_REFERENCE':
            semantic.append(f"{p['profile_id']}: wearable profile needs target mass or explicit study-only status")
        if 'measured' in p.get('notes', '').lower() and 'not measured' not in p.get('notes', '').lower():
            semantic.append(f"{p['profile_id']}: notes may misrepresent assumptions as measurements")
    result = {'status': 'PASS' if not errors and not semantic else 'FAIL',
              'schema_error_count': len(errors), 'semantic_error_count': len(semantic),
              'schema_errors': [{'path': '/'.join(str(x) for x in e.path), 'message': e.message} for e in errors],
              'semantic_errors': semantic,
              'evidence_class': 'input validation only; does not establish physical truth or requirement appropriateness',
              'profiles': ids}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS' else 1

if __name__ == '__main__':
    raise SystemExit(main())
