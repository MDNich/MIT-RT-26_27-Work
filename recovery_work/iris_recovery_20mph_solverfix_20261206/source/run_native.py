"""Run 2,000 paired native ascents to exact recovery deployment states, with resumable, hash-checked batches."""
from pathlib import Path
import csv
import hashlib
import json
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
JAR = Path(os.environ.get('OR_JAR', '/Users/mdn/Developer/ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar'))
WORKERS = 8
work = ROOT / 'work/ascents'
work.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(JAR) == '17ecb4e2b85839dbcc31e6714b1c2caa61cf9f4426f8dc6d6a0a9f00e5836427'
provenance = json.loads((ROOT / 'inputs/provenance.json').read_text())
for name, expected in provenance['inputs'].items():
    assert sha(ROOT / 'inputs' / name) == expected, name
signature = {'jar_sha256': sha(JAR), 'source_sha256': sha(ROOT / 'source/NativeRecovery.java'),
             'cases_sha256': sha(ROOT / 'inputs/wind-cases.csv'), 'workers': WORKERS,
             'inputs': provenance['inputs'], 'dt_s': .05, 'launch_guide_m': 6.096, 'mode': 'native to first recovery deployment'}
key = work / 'cache-key.json'
if key.exists():
    assert json.loads(key.read_text()) == signature, 'Cached inputs changed'
else:
    assert not list(work.glob('results-*.jsonl'))
    key.write_text(json.dumps(signature, indent=2) + '\n')
quiet = work / 'logback.xml'
quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac', '-cp', str(JAR), '-d', str(work), str(ROOT / 'source/NativeRecovery.java')], check=True)
cases = list(csv.DictReader((ROOT / 'inputs/wind-cases.csv').open()))
assert len(cases) == 2000
jobs = []
start = time.monotonic()
try:
    for worker in range(WORKERS):
        rows = cases[worker::WORKERS]
        src, dst = work / f'cases-{worker}.csv', work / f'results-{worker}.jsonl'
        with src.open('w') as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(rows)
        if dst.exists() and len(dst.read_text().splitlines()) == 2*len(rows):
            jobs.append((None, dst, None)); continue
        log = (work / f'worker-{worker}.log').open('w')
        proc = subprocess.Popen(['java', '-Xmx3g', '-Djava.awt.headless=true',
            f'-Dlogback.configurationFile={quiet}', '-cp', os.pathsep.join([str(work), str(JAR)]),
            'NativeRecovery', str(ROOT), str(src), str(dst), '.05', 'handoff'], stdout=log, stderr=log)
        jobs.append((proc, dst, log))
    while True:
        done = sum(len(dst.read_text().splitlines())//2 if dst.exists() else 0 for _, dst, _ in jobs)
        print(f'{done}/2000 paired native ascents; {time.monotonic()-start:.0f} s elapsed', flush=True)
        active = False
        for proc, dst, log in jobs:
            if proc is None: continue
            rc = proc.poll()
            if rc is None: active = True
            elif rc != 0: raise RuntimeError(f'Native worker failed; see {dst.parent}; exit {rc}')
        if not active: break
        time.sleep(10)
finally:
    for proc, _, log in jobs:
        if proc is not None and proc.poll() is None: proc.terminate()
        if log is not None: log.close()
results = [json.loads(line) for _, dst, _ in jobs for line in dst.read_text().splitlines()]
assert len(results) == 4000
assert len({(r['stage'], r['case_id']) for r in results}) == 4000
results.sort(key=lambda r: (int(r['case_id']), r['stage']))
with (ROOT / 'results/native-ascents.jsonl').open('w') as f:
    for r in results: f.write(json.dumps(r, separators=(',', ':')) + '\n')
(ROOT / 'results/engine.json').write_text(json.dumps(signature, indent=2) + '\n')
print('Saved 4,000 stage outcomes from 2,000 paired native ascent attempts.', flush=True)
