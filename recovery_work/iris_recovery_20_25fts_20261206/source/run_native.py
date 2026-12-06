"""Run both full native ascent ensembles concurrently using all available cores."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import hashlib
import json
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
JAR = Path(os.environ.get('OR_JAR', '/Users/mdn/Developer/ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar'))
WORKERS = os.cpu_count() or 1
WORK = ROOT/'work/ascents'
WORK.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(JAR) == '17ecb4e2b85839dbcc31e6714b1c2caa61cf9f4426f8dc6d6a0a9f00e5836427'
provenance = json.loads((ROOT/'inputs/provenance.json').read_text())
for name, expected in provenance['inputs'].items():
    assert sha(ROOT/'inputs'/name)==expected, name
signature = {'jar_sha256':sha(JAR), 'source_sha256':sha(ROOT/'source/NativeRecovery.java'),
             'workers':WORKERS, 'inputs':provenance['inputs'], 'requested_dt_s':.05,
             'effective_native_ascent_dt_s':.0025, 'launch_guide_m':6.096,
             'mode':'native to first recovery deployment',
             'scenario_wind_sha256':{str(m):sha(ROOT/f'scenarios/{m}fts/inputs/wind-cases.csv') for m in [20,25]},
             'jvm_options':['-Xmx2g','-XX:ActiveProcessorCount=1','-XX:+UseSerialGC']}
key = WORK/'cache-key.json'
if key.exists():
    assert json.loads(key.read_text())==signature, 'Cached inputs changed'
else:
    assert not list(WORK.glob('results-*.jsonl'))
    key.write_text(json.dumps(signature, indent=2)+'\n')
quiet = WORK/'logback.xml'
quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac','-cp',str(JAR),'-d',str(WORK),str(ROOT/'source/NativeRecovery.java')],check=True)
groups = {m:list(csv.DictReader((ROOT/f'scenarios/{m}fts/inputs/wind-cases.csv').open())) for m in [20,25]}
assert all(len(g)==2000 for g in groups.values())
jobs=[]
# Independent full-native landing checks: median and strongest reference winds.
check_jobs=[]
for mean in [20,25]:
    ordered=sorted(groups[mean],key=lambda r:float(r['wind10_mps']))
    for label,row in [('median',ordered[len(ordered)//2]),('maximum',ordered[-1])]:
        src=WORK/f'native-check-{mean}fts-{label}.csv'
        dst=ROOT/f'scenarios/{mean}fts/results/native-check-{label}.jsonl'
        with src.open('w') as f:
            w=csv.DictWriter(f,fieldnames=row.keys(),lineterminator='\n');w.writeheader();w.writerow(row)
        check_jobs.append((mean,src,dst,1))
# Interleave the two ensembles throughout the queue; each batch has 100 paired flights.
for batch in range(20):
    for mean in [20,25]:
        rows=groups[mean][batch::20]
        src=WORK/f'cases-{mean}fts-{batch:02}.csv'
        dst=WORK/f'results-{mean}fts-{batch:02}.jsonl'
        with src.open('w') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
        jobs.append((mean,src,dst,len(rows)))

def execute(job):
    mean,src,dst,count=job
    if dst.exists() and len(dst.read_text().splitlines())==2*count:
        return
    with dst.with_suffix('.log').open('w') as log:
        subprocess.run(['java',*signature['jvm_options'],'-Djava.awt.headless=true',
            f'-Dlogback.configurationFile={quiet}','-cp',os.pathsep.join([str(WORK),str(JAR)]),
            'NativeRecovery',str(ROOT),str(src),str(dst),'.05',
            'full' if src.name.startswith('native-check-') else 'handoff'],stdout=log,stderr=log,check=True)

start=time.monotonic()
print(f'Using {WORKERS} simultaneous native workers across 20 ft/s and 25 ft/s ensembles.',flush=True)
with ThreadPoolExecutor(max_workers=WORKERS) as pool:
    futures=[pool.submit(execute,job) for job in check_jobs+jobs]
    while True:
        counts={m:sum(len(dst.read_text().splitlines())//2 if dst.exists() else 0
                      for mean,_,dst,_ in jobs if mean==m) for m in [20,25]}
        print(f'{counts}; paired flights / 2000 per wind; elapsed {time.monotonic()-start:.0f} s',flush=True)
        for future in futures:
            if future.done():future.result()
        if all(future.done() for future in futures):break
        time.sleep(20)
for mean in [20,25]:
    rows=[json.loads(s) for m,_,dst,_ in jobs if m==mean for s in dst.read_text().splitlines()]
    assert len(rows)==4000 and len({(r['stage'],r['case_id']) for r in rows})==4000
    rows.sort(key=lambda r:(int(r['case_id']),r['stage']))
    target=ROOT/f'scenarios/{mean}fts/results/native-ascents.jsonl'
    with target.open('w') as f:
        for row in rows:f.write(json.dumps(row,separators=(',',':'))+'\n')
signature['elapsed_seconds']=time.monotonic()-start
(ROOT/'results/engine.json').write_text(json.dumps(signature,indent=2)+'\n')
print('Saved 8,000 stage outcomes from 4,000 paired native ascent attempts.',flush=True)
