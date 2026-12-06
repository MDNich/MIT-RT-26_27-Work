"""Audit every plotted case and the independent native/convergence checks."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
def read(name):
    return [json.loads(s) for s in (ROOT/'results'/name).read_text().splitlines()]
def key(r):
    return r['regime'], r['case_id'], r['stage']
def dist(a, b):
    return math.hypot(a['landing_east_m']-b['landing_east_m'], a['landing_north_m']-b['landing_north_m'])

native = {key(r):r for r in read('pilot.jsonl')}
handoff = {key(r):r for r in read('pilot-ascents.jsonl')}
recovery = {key(r):r for r in read('pilot-recovery.jsonl')}
halfdt = {key(r):r for r in read('pilot-recovery-dt0025.jsonl')}
assert len(native) == len(handoff) == len(recovery) == len(halfdt) == 16
checks = []
for k, r in recovery.items():
    n, h, small = native[k], handoff[k], halfdt[k]
    assert n['outcome'] == 'complete' and h['outcome'] == 'handoff'
    for field in ['apogee_time_s','apogee_agl_m','apogee_east_m','apogee_north_m']:
        assert n[field] == h[field], (k, field)
    error = dist(n, r)
    dt_error = dist(r, small)
    assert error < 20., (k, error)
    assert dt_error < .02, (k, dt_error)
    checks.append({'case':k, 'landing_difference_native_m':error,
                   'landing_difference_dt_halving_m':dt_error,
                   'landing_time_difference_native_s':r['landing_time_s']-n['landing_time_s'],
                   'touchdown_speed_difference_native_mps':r['landing_vertical_mps']-n['landing_vertical_mps']})

native_convergence = []
convergence_landings = {key(r):r for r in read('native-convergence-landings.jsonl')}
for r in read('native-convergence-actual-dt000125.jsonl'):
    original = handoff[key(r)]
    assert r['outcome'] == 'handoff'
    error = abs(r['apogee_agl_m'] - original['apogee_agl_m'])
    landing_error = dist(convergence_landings[key(r)], recovery[key(r)])
    assert error/original['apogee_agl_m'] < .001
    assert landing_error/1609.344 < .02
    native_convergence.append({'case':key(r), 'apogee_difference_m':error,
                              'relative_apogee_difference':error/original['apogee_agl_m'],
                              'landing_difference_miles':landing_error/1609.344})
assert len(native_convergence) == 6

ascents = read('native-ascents.jsonl')
landings = read('landing-results.jsonl')
assert len(ascents) == len(landings) == 4000
assert {key(r) for r in ascents} == {key(r) for r in landings}
assert all(r['outcome']=='handoff' for r in ascents)
assert all(r['outcome']=='complete' for r in landings)
assert {int(r['case_id']) for r in landings} == set(range(2000))
full_by_key = {key(r):r for r in ascents}
for k, r in handoff.items():
    if r['regime'] == 'mean20':
        assert full_by_key[k] == r, ('Pilot and full native run differ', k)
for r in landings:
    h = r['handoff']
    assert r['landing_time_s'] > h['time_s'] > 0
    assert r['landing_vertical_mps'] > 0
    assert not any(e['type']=='SIM_ABORT' for e in r['native_events'])
    assert len(r['deployments']) == (1 if r['stage']=='Booster' else 2)
    assert all(math.isfinite(r[k]) for k in ['landing_east_m','landing_north_m','landing_time_s','landing_vertical_mps'])

receipt = {
    'paired_wind_draws':2000, 'native_stage_handoffs':4000, 'completed_recoveries':4000,
    'discarded_wind_draws':0, 'effective_launch_guide_ft':20,
    'full_batch_reproduces_all_seven_windy_pilots_exactly':True,
    'full_native_pilot_stage_flights':16,
    'pilot_checks':checks, 'native_ascent_actual_dt_halving':native_convergence,
    'requested_native_step_s':.05, 'actual_native_ascent_step_s':.0025,
    'native_convergence_actual_step_s':.00125,
    'maximum_native_landing_difference_miles':max(r['landing_difference_native_m'] for r in checks)/1609.344,
    'maximum_recovery_dt_halving_difference_miles':max(r['landing_difference_dt_halving_m'] for r in checks)/1609.344,
    'maximum_native_dt_halving_landing_difference_miles':max(r['landing_difference_miles'] for r in native_convergence),
    'sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
              for d in ['inputs','source','results','figures'] for p in sorted((ROOT/d).rglob('*'))
              if p.is_file() and '__pycache__' not in p.parts and p.name!='validation.json'},
}
(ROOT/'results/validation.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k not in ['sha256','pilot_checks','native_ascent_actual_dt_halving']},indent=2))
