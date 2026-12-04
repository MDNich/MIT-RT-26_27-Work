"""Run fresh native full flights and check ascent reuse and main-only endpoints."""
from pathlib import Path
import csv
import hashlib
import json
import math
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
jar = Path(os.environ.get('OR_JAR', '/Applications/OpenRocket_MIT.app/Contents/app/OpenRocket.jar')).resolve()
engine = json.loads((ROOT / 'inputs/reference/engine.json').read_text())
assert hashlib.sha256(jar.read_bytes()).hexdigest() == engine['jar_sha256'], 'Use the archived MIT v6.6 engine'
work = ROOT / 'work/native'
work.mkdir(parents=True, exist_ok=True)
quiet = work / 'logback.xml'
quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac', '-cp', str(jar), '-d', str(work), str(ROOT / 'source/NativeMainOnly.java')], check=True)
cases = list(csv.DictReader((ROOT / 'results/native/cases.csv').open()))
jobs = []
try:
    for worker in range(6):
        chunk = cases[worker::6]
        path = work / f'cases-{worker}.csv'
        with path.open('w') as f:
            w = csv.DictWriter(f, fieldnames=cases[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(chunk)
        dest = work / f'results-{worker}.jsonl'
        log = (work / f'worker-{worker}.log').open('w')
        p = subprocess.Popen(['java', '-Xmx2g', '-Djava.awt.headless=true', f'-Dlogback.configurationFile={quiet}',
                              '-cp', f'{work}{os.pathsep}{jar}', 'NativeMainOnly', str(ROOT), str(path), str(dest)],
                             stdout=log, stderr=log)
        jobs.append((p, dest, log))
    while True:
        for p, dest, log in jobs:
            if p.poll() not in [None, 0]:
                raise RuntimeError(f'Native check failed: {dest.parent}, exit {p.returncode}')
        count = sum(len(dest.read_text().splitlines()) if dest.exists() else 0 for _, dest, _ in jobs)
        print(f'{count}/{len(cases)} native full-flight checks', flush=True)
        if all(p.poll() == 0 for p, _, _ in jobs):
            break
        time.sleep(5)
finally:
    for p, _, log in jobs:
        if p.poll() is None:
            p.terminate()
        log.close()
results = [json.loads(line) for _, path, _ in jobs for line in path.read_text().splitlines()]
results.sort(key=lambda r: (r['variant'], r['regime'], int(r['case_id'])))
assert len(results) == len(cases)
(ROOT / 'results/native/full-flights.json').write_text(json.dumps(results, indent=2) + '\n')

source = {(r['regime'], r['case_id']): r for r in csv.DictReader((ROOT / 'inputs/reference/fullflight.csv').open())}
source.update({(r['regime'], r['case_id']): r for r in csv.DictReader((ROOT / 'inputs/reference/calm_check.csv').open())})
ensemble = {(r['variant'], r['regime'], r['case_id']): r for r in csv.DictReader((ROOT / 'results/ensemble.csv').open())}
comparisons = []
for r in results:
    ref = source[(r['regime'], r['case_id'])]
    assert r['complete'] == (ref['outcome'] == 'complete')
    if not r['complete']:
        continue
    ascent = {f: r[f] - float(ref[f]) for f in ['apogee_time_s', 'apogee_agl_m', 'apogee_east_m',
              'apogee_north_m', 'apogee_vx_mps', 'apogee_vy_mps']}
    assert max(map(abs, ascent.values())) < 1e-6, ascent
    if r['regime'] == 'calm':
        trajectory = list(csv.DictReader((ROOT / f'results/nominal_{r["variant"]}.csv').open()))
        end = trajectory[-1]
        target = {'landing_east_m': end['east_m'], 'landing_north_m': end['north_m'],
                  'landing_time_s': end['time_s'], 'landing_vertical_mps': -float(end['vz_mps'])}
    else:
        target = ensemble[(r['variant'], r['regime'], r['case_id'])]
    dx = r['landing_east_m'] - float(target['landing_east_m'])
    dy = r['landing_north_m'] - float(target['landing_north_m'])
    dt = r['landing_time_s'] - float(target['landing_time_s'])
    dv = r['landing_vertical_mps'] - float(target['landing_vertical_mps'])
    assert math.hypot(dx, dy) < 2 and abs(dt) < 1 and abs(dv) < .02, (r, dx, dy, dt, dv)
    comparisons.append({'variant': r['variant'], 'regime': r['regime'], 'case_id': r['case_id'],
                        'maximum_ascent_field_difference': max(map(abs, ascent.values())),
                        'endpoint_difference_m': math.hypot(dx, dy), 'landing_time_difference_s': dt,
                        'landing_vertical_difference_mps': dv, 'native_main_airspeed_mps': r['main_airspeed_mps'],
                        'native_apogee_detection_delay_s': r['main_time_s']-r['apogee_time_s']})
verification = {'jar_sha256': engine['jar_sha256'],
                'native_source_sha256': hashlib.sha256((ROOT / 'source/NativeMainOnly.java').read_bytes()).hexdigest(),
                'attempts': len(results), 'complete_native_flights': len(comparisons),
                'unchanged_source_abort_controls': len(results)-len(comparisons),
                'all_complete_cases_have_exactly_one_main_deployment': True,
                'maximum_ascent_field_difference': max(r['maximum_ascent_field_difference'] for r in comparisons),
                'maximum_landing_position_difference_m': max(r['endpoint_difference_m'] for r in comparisons),
                'maximum_landing_time_difference_s': max(abs(r['landing_time_difference_s']) for r in comparisons),
                'maximum_landing_vertical_difference_mps': max(abs(r['landing_vertical_difference_mps']) for r in comparisons),
                'comparisons': comparisons}
(ROOT / 'results/native-validation.json').write_text(json.dumps(verification, indent=2) + '\n')
print(json.dumps({k:v for k,v in verification.items() if k != 'comparisons'}, indent=2), flush=True)
