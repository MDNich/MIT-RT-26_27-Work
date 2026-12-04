"""Validate completed native batches and add reproducible conditional statistics.

Run after run_fullflight.py. A failed trajectory is never assigned a landing;
all radius statistics and their sampling intervals condition on completion.
"""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader((ROOT / 'results/fullflight.csv').open()))
summary_path = ROOT / 'results/fullflight-summary.json'
summary = json.loads(summary_path.read_text())
n = summary['samples_per_regime']
regimes = ['light', 'moderate', 'breezy']
wind_fields = ['wind10_mps', 'wind_from_rad', 'aloft_gain', 'turn_rad']
original = {(r['regime'], r['case_id']): r for r in
            csv.DictReader((ROOT / 'results/ensemble.csv').open())
            if r['model'] == 'ork_geometry' and int(r['case_id']) < n}
assert len(rows) == 3 * n
assert len({(r['regime'], r['case_id']) for r in rows}) == len(rows)
assert {(r['regime'], r['case_id']) for r in rows} == set(original)
source_hash = hashlib.sha256((ROOT / 'source/NativeFullFlight.java').read_bytes()).hexdigest()
assert source_hash == summary['source_sha256'], 'Native harness changed after execution'
inputs = json.loads((ROOT / 'inputs/provenance.json').read_text())['inputs']
for name, expected in inputs.items():
    assert hashlib.sha256((ROOT / 'inputs' / name).read_bytes()).hexdigest() == expected
mass = json.loads((ROOT / 'results/native_audit.json').read_text())['updated_booster_burnout_mass_kg']
for r in rows:
    reference = original[(r['regime'], r['case_id'])]
    assert all(float(r[f]) == float(reference[f]) for f in wind_fields)
    assert float(r['rail_length_m']) == summary['rail_length_m']
    if r['ground_hit'] == 'true':
        radius = math.hypot(float(r['landing_east_m']), float(r['landing_north_m']))
        assert math.isclose(radius, float(r['pad_radius_m']), abs_tol=1e-7)
    else:
        assert all(math.isnan(float(r[f])) for f in
                   ['landing_time_s', 'landing_east_m', 'landing_north_m', 'pad_radius_m'])
    if r['outcome'] == 'complete':
        assert r['ground_hit'] == 'true' and int(r['deployments']) == 2
        assert float(r['apogee_agl_m']) > 0
        assert float(r['landing_time_s']) > float(r['apogee_time_s']) > 0
        assert float(r['landing_vertical_mps']) > 0
        assert math.isclose(float(r['landing_mass_kg']), mass, abs_tol=1e-7)
        assert all(math.isfinite(float(r[f])) for f in
                   ['apogee_east_m', 'apogee_north_m', 'apogee_vx_mps', 'apogee_vy_mps'])

rng = np.random.Generator(np.random.PCG64(20261205))
for regime in regimes:
    group = [r for r in rows if r['regime'] == regime]
    ok = [r for r in group if r['outcome'] == 'complete']
    failed = [r for r in group if r['outcome'] != 'complete']
    s = summary['regimes'][regime]
    assert s['complete'] == len(ok) and s['aborted_or_incomplete'] == len(failed)
    s['completion_fraction'] = len(ok) / len(group)
    s['abort_messages'] = dict(Counter(r['booster_warnings'].split('; ')[-1] for r in failed))
    s['attempted_mean_wind10_mph'] = float(np.mean([float(r['wind10_mps']) for r in group]) / .44704)
    if not ok:
        continue
    s['completed_mean_wind10_mph'] = float(np.mean([float(r['wind10_mps']) for r in ok]) / .44704)
    radius = np.array([float(r['pad_radius_m']) for r in ok])
    boot = np.array([np.percentile(rng.choice(radius, len(radius), replace=True), 95)
                     for _ in range(1000)])
    s['r95_bootstrap_95pct_interval_m'] = list(map(float, np.percentile(boot, [2.5, 97.5])))
    recovery_shift = np.array([math.hypot(float(r['landing_east_m']) - float(r['apogee_east_m']),
                                         float(r['landing_north_m']) - float(r['apogee_north_m'])) for r in ok])
    s['apogee_to_landing_displacement_m'] = {f'p{q}': float(np.percentile(recovery_shift, q)) for q in [50, 95]}
    s['maximum_completed_pad_radius_m'] = float(radius.max())

summary['csv_sha256'] = hashlib.sha256((ROOT / 'results/fullflight.csv').read_bytes()).hexdigest()
summary['input_sha256'] = inputs
summary['validation'] = {
    'unique_case_ids_and_expected_counts': True,
    'exact_same_wind_draws_as_original_recovery_ensemble': True,
    'no_fabricated_landings_for_missing_ground_hits': True,
    'complete_cases_have_apogee_two_deployments_ground_hit_and_expected_mass': True,
    'distances_recomputed_from_pad_coordinates': True,
    'radius_statistics_condition_on_complete_native_flights': True,
}
summary['bootstrap'] = {'resamples': 1000, 'seed': 20261205,
                        'method': 'PCG64, resample completed pad radii within each regime; percentile interval',
                        'scope': 'finite-sample variation conditional on completion; not wind/model uncertainty'}
summary_path.write_text(json.dumps(summary, indent=2) + '\n')
print('Validated all', len(rows), 'attempts; no failed case was given a fabricated landing.')
for regime in regimes:
    s = summary['regimes'][regime]
    print(regime, s['complete'], '/', s['attempted'], 'complete;',
          'R95 (m):', s.get('pad_radius_m', {}).get('p95'),
          '95% sampling interval (m):', s.get('r95_bootstrap_95pct_interval_m'))
