"""Check branch pruning and RK4 step refinement in calm and nonzero wind."""
from pathlib import Path
import csv
import json
import math
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
jar = Path(os.environ.get('OR_JAR', ROOT / '../../../ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar')).resolve()
work = ROOT / 'work/fullflight-check'
out = ROOT / 'results/fullflight_checks'
work.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
case = next(r for r in csv.DictReader((ROOT / 'results/ensemble.csv').open())
            if r['model'] == 'ork_geometry' and r['regime'] == 'light' and r['case_id'] == '0')
fields = ['regime', 'case_id', 'wind10_mps', 'wind_from_rad', 'aloft_gain', 'turn_rad']
with (out / 'cases.csv').open('w') as f:
    writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
    writer.writeheader()
    writer.writerow(dict(zip(fields, ['calm', '-1', 0, 0, 1, 0])))
    writer.writerow(case)
quiet = work / 'logback.xml'
quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac', '-cp', str(jar), '-d', str(work),
                str(ROOT / 'source/NativeFullFlight.java'),
                str(ROOT / 'source/NativeFullFlightStepCheck.java')], check=True)
base = ['java', '-Xmx2g', '-Djava.awt.headless=true', f'-Dlogback.configurationFile={quiet}',
        '-cp', f'{work}:{jar}']
for label, main, mode in [('baseline', ['NativeFullFlight'], 'pruned'),
                          ('unpruned', ['NativeFullFlight'], 'unpruned'),
                          ('refined', ['NativeFullFlightStepCheck', '0.00125'], 'pruned')]:
    with (work / f'{label}.log').open('w') as log:
        subprocess.run(base + main + [str(ROOT), str(out / 'cases.csv'),
                                      str(out / f'{label}.csv'), mode, '1.0'],
                       stdout=log, stderr=log, check=True)

def read(label):
    return {(r['regime'], r['case_id']): r for r in csv.DictReader((out / f'{label}.csv').open())}

baseline = read('baseline')
columns = ['apogee_time_s', 'apogee_agl_m', 'apogee_east_m', 'apogee_north_m',
           'landing_time_s', 'landing_east_m', 'landing_north_m', 'landing_vertical_mps']
branch_errors = {}
for key, r in read('unpruned').items():
    b = baseline[key]
    assert r['outcome'] == b['outcome'] == 'complete'
    error = {field: float(r[field]) - float(b[field]) for field in columns}
    assert all(x == 0 for x in error.values()), error
    branch_errors['/'.join(key)] = error
branch_result = {'pruned_vs_unpruned_errors': branch_errors,
                 'statement': 'Stopping only the detached sustainer leaves the booster trajectory unchanged in calm and nonzero-wind verification cases.'}
(ROOT / 'results/fullflight-branch-verification.json').write_text(json.dumps(branch_result, indent=2) + '\n')
step_result = {'baseline_rk4_step_s': .0025, 'refined_rk4_step_s': .00125,
               'scope': 'Two full native flights; recovery/event stepping remains native. This does not validate aerodynamic or weather assumptions.',
               'cases': {}}
for key, r in read('refined').items():
    b = baseline[key]
    assert r['outcome'] == b['outcome'] == 'complete'
    error = {field: float(r[field]) - float(b[field]) for field in columns}
    error['landing_position_difference_m'] = math.hypot(error['landing_east_m'], error['landing_north_m'])
    step_result['cases']['/'.join(key)] = error
(ROOT / 'results/fullflight-step-verification.json').write_text(json.dumps(step_result, indent=2) + '\n')
print('Branch-pruning and step-refinement checks complete.')
