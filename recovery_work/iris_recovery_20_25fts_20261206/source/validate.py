"""Reject missing draws; compare recovery against independent native landings."""
from pathlib import Path
import csv
import hashlib
import json
import math
import numpy as np
from recovery import recover

ROOT=Path(__file__).resolve().parents[1]
def read(path):return [json.loads(line) for line in path.read_text().splitlines()]
def key(row):return row['stage'],int(row['case_id'])
def distance(a,b):return math.hypot(a['landing_east_m']-b['landing_east_m'],a['landing_north_m']-b['landing_north_m'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt={'rocket':'Iris iteration 6','nominal_means_fts':[20,25],
         'effective_launch_guide_ft':20,'scenarios':{},
         'native_euler_vs_rk4_absolute_tolerance_miles':.02,
         'native_euler_vs_rk4_relative_radius_tolerance':.005,
         'flight_conditions':json.loads((ROOT/'inputs/flight-settings.json').read_text()),
         'engine_sha256':json.loads((ROOT/'results/engine.json').read_text())['jar_sha256']}
for mean in [20,25]:
    folder=ROOT/f'scenarios/{mean}fts'
    cases=list(csv.DictReader((folder/'inputs/wind-cases.csv').open()))
    ascents=read(folder/'results/native-ascents.jsonl')
    landings=read(folder/'results/landing-results.jsonl')
    expected={(stage,n) for stage in ['Booster','Sustainer'] for n in [int(c['case_id']) for c in cases]}
    assert len(ascents)==len(landings)==400
    assert {key(r) for r in ascents}=={key(r) for r in landings}==expected
    assert all(r['outcome']=='handoff' and r['branch_found'] for r in ascents)
    assert all(r['outcome']=='complete' for r in landings)
    indexed={key(r):r for r in read(folder/'results/native-check-ascents.jsonl')}
    for r in ascents:
        if key(r) in indexed:assert r==indexed[key(r)]
    by_wind={int(c['case_id']):c for c in cases}
    for r in landings:
        source=by_wind[int(r['case_id'])]
        for k in ['wind10_mps','wind_from_rad','aloft_gain','turn_rad']:
            assert r[k]==float(source[k]),(key(r),k)
        assert all(math.isfinite(r[k]) for k in ['landing_time_s','landing_east_m','landing_north_m','landing_vertical_mps'])
        assert r['landing_time_s']>r['handoff']['time_s']>r['apogee_time_s']>0
        assert r['landing_vertical_mps']>0
        assert not any(e['type']=='SIM_ABORT' for e in r['native_events'])
        assert r['deployments']==(['Boost Main Parachute'] if r['stage']=='Booster' else ['Sus Drogue Parachute','Sus Main Parachute'])
        assert sum(e['type']=='IGNITION' for e in r['native_events'])==(1 if r['stage']=='Booster' else 2)
        assert any(e['type']=='STAGE_SEPARATION' for e in r['native_events'])
        assert any(e['type']=='GROUND_HIT' for e in r['recovery_events'])
    full=[r for label in ['median','maximum'] for r in read(folder/f'results/native-check-{label}.jsonl')]
    assert len(full)==4 and all(r['outcome']=='complete' for r in full)
    pilot_handoffs=[indexed[key(r)] for r in full]
    standard={key(r):r for r in recover(pilot_handoffs,.05)}
    smaller={key(r):r for r in recover(pilot_handoffs,.025)}
    checks=[]
    for reference in full:
        h=indexed[key(reference)];s=standard[key(reference)];small=smaller[key(reference)]
        for k in ['apogee_agl_m','apogee_time_s','apogee_east_m','apogee_north_m']:
            assert h[k]==reference[k],(key(reference),k)
        error=distance(reference,s);step_error=distance(s,small)
        native_radius=math.hypot(reference['landing_east_m'],reference['landing_north_m'])
        # Different integration orders: native recovery is Euler, continuation RK4.
        # Require both 0.02 miles absolute and 0.5% of native landing radius.
        assert error/1609.344<.02,(key(reference),error)
        assert error/native_radius<.005,(key(reference),error/native_radius)
        assert step_error<.02,(key(reference),step_error)
        checks.append({'stage':reference['stage'],'case_id':reference['case_id'],
                       'landing_difference_native_miles':error/1609.344,
                       'landing_difference_native_fraction':error/native_radius,
                       'recovery_step_halving_difference_miles':step_error/1609.344,
                       'landing_time_difference_s':s['landing_time_s']-reference['landing_time_s']})
    with (folder/'results/check-recovery-dt0025.jsonl').open('w') as f:
        for r in smaller.values():f.write(json.dumps(r,separators=(',',':'))+'\n')
    receipt['scenarios'][str(mean)]={'paired_wind_cases':200,'stage_landings':400,'excluded':0,
        'realized_mean_reference_fts':float(np.mean([float(c['wind10_mps'])/.3048 for c in cases])),
        'full_native_check_stage_flights':4,'checks':checks,
        'maximum_native_landing_error_miles':max(c['landing_difference_native_miles'] for c in checks),
        'maximum_recovery_step_halving_error_miles':max(c['recovery_step_halving_difference_miles'] for c in checks)}
receipt['sha256']={str(p.relative_to(ROOT)):sha(p)
    for folder in ['inputs','source','scenarios'] for p in sorted((ROOT/folder).rglob('*'))
    if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.log']}
(ROOT/'results/validation.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k!='sha256'},indent=2))
