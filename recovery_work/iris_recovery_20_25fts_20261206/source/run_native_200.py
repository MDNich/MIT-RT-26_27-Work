"""Complete a fixed 200-case sample per wind, reusing matching iteration 6 states."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import hashlib
import json
import os
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
JAR=Path(os.environ.get('OR_JAR','/Users/mdn/Developer/ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar'))
WORK=ROOT/'work/reduced'
WORK.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original_cache=ROOT/'work/ascents/cache-key.json'
if original_cache.exists():
    signature=json.loads(original_cache.read_text())
else:
    provenance=json.loads((ROOT/'inputs/provenance.json').read_text())
    signature={'jar_sha256':'17ecb4e2b85839dbcc31e6714b1c2caa61cf9f4426f8dc6d6a0a9f00e5836427',
        'source_sha256':sha(ROOT/'source/NativeRecovery.java'), 'inputs':provenance['inputs'],
        'workers':os.cpu_count() or 1,'requested_dt_s':.05,'effective_native_ascent_dt_s':.0025,
        'launch_guide_m':6.096,'mode':'native to first recovery deployment',
        'scenario_wind_sha256':{str(m):sha(ROOT/f'scenarios/{m}fts/inputs/wind-population-2000.csv') for m in [20,25]},
        'jvm_options':['-Xmx2g','-XX:ActiveProcessorCount=1','-XX:+UseSerialGC']}
assert sha(JAR)==signature['jar_sha256']
assert sha(ROOT/'source/NativeRecovery.java')==signature['source_sha256']
for name,expected in signature['inputs'].items():assert sha(ROOT/'inputs'/name)==expected,name
selected={20*j+k for j in range(40) for k in range(5)}
assert len(selected)==200
cached={};groups={};checks={};pending=[]
for mean in [20,25]:
    folder=ROOT/f'scenarios/{mean}fts'
    full=folder/'inputs/wind-population-2000.csv'
    wind=folder/'inputs/wind-cases.csv'
    if not full.exists():full.write_bytes(wind.read_bytes())
    assert sha(full)==signature['scenario_wind_sha256'][str(mean)]
    all_cases=list(csv.DictReader(full.open()))
    groups[mean]={int(c['case_id']):c for c in all_cases}
    subset=[c for c in all_cases if int(c['case_id']) in selected]
    with wind.open('w') as f:
        w=csv.DictWriter(f,fieldnames=subset[0].keys(),lineterminator='\n');w.writeheader();w.writerows(subset)
    config=json.loads((folder/'inputs/scenario.json').read_text())
    config.update(wind_cases=200,wind_cases_sha256=sha(wind),
        sample_selection='case_id = 20*j+k, j=0..39, k=0..4; fixed interleaved streams, independent of outcome',
        selected_case_ids=sorted(selected))
    (folder/'inputs/scenario.json').write_text(json.dumps(config,indent=2)+'\n')
    # Read only complete JSON lines and retain only complete stage pairs.
    collected={}
    paths=list((ROOT/'work/ascents').glob(f'results-{mean}fts-*.jsonl'))+list(WORK.glob(f'results-{mean}fts-*.jsonl'))
    for path in paths:
        for line in path.read_text().splitlines():
            try:r=json.loads(line)
            except json.JSONDecodeError:continue
            collected[(int(r['case_id']),r['stage'])]=r
    cached[mean]={k:r for k,r in collected.items()
                  if all((k[0],stage) in collected for stage in ['Booster','Sustainer'])}
    full_checks=[json.loads(s) for label in ['median','maximum']
                 for s in (folder/f'results/native-check-{label}.jsonl').read_text().splitlines()]
    checks[mean]={int(r['case_id']) for r in full_checks}
    needed=selected|checks[mean]
    for case in sorted(needed):
        if (case,'Booster') not in cached[mean]:pending.append((mean,groups[mean][case]))
    print(f'{mean} ft/s: reusing {sum((case,"Booster") in cached[mean] for case in selected)}/200 paired flights.',flush=True)
quiet=WORK/'logback.xml';quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac','-cp',str(JAR),'-d',str(WORK),str(ROOT/'source/NativeRecovery.java')],check=True)
jobs=[]
for mean in [20,25]:
    todo=[c for m,c in pending if m==mean]
    # Five workers per scenario; 10 concurrent workers on this host.
    for batch in range(5):
        rows=todo[batch::5]
        if not rows:continue
        # Preserve prior partial batch files for a later resume.
        token=time.time_ns()
        src=WORK/f'cases-{mean}fts-{batch}-{token}.csv';dst=WORK/f'results-{mean}fts-{batch}-{token}.jsonl'
        with src.open('w') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
        jobs.append((mean,src,dst))
def execute(job):
    mean,src,dst=job
    with dst.with_suffix('.log').open('w') as log:
        subprocess.run(['java',*signature['jvm_options'],'-Djava.awt.headless=true',
            f'-Dlogback.configurationFile={quiet}','-cp',os.pathsep.join([str(WORK),str(JAR)]),
            'NativeRecovery',str(ROOT),str(src),str(dst),'.05','handoff'],check=True,stdout=log,stderr=log)
start=time.monotonic()
with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
    futures=[pool.submit(execute,job) for job in jobs]
    while True:
        for f in futures:
            if f.done():f.result()
        done=sum(len(dst.read_text().splitlines())//2 if dst.exists() else 0 for _,_,dst in jobs)
        print(f'Additional paired flights {done}/{len(pending)}; elapsed {time.monotonic()-start:.0f} s',flush=True)
        if all(f.done() for f in futures):break
        time.sleep(10)
for mean in [20,25]:
    for m,_,path in jobs:
        if m!=mean:continue
        for line in path.read_text().splitlines():
            r=json.loads(line);cached[mean][(int(r['case_id']),r['stage'])]=r
    folder=ROOT/f'scenarios/{mean}fts/results'
    for name,ids in [('native-ascents.jsonl',selected),('native-check-ascents.jsonl',checks[mean])]:
        rows=[cached[mean][(case,stage)] for case in sorted(ids) for stage in ['Booster','Sustainer']]
        assert all(r['outcome']=='handoff' for r in rows), 'Retain and diagnose failures; never filter them'
        with (folder/name).open('w') as f:
            for r in rows:f.write(json.dumps(r,separators=(',',':'))+'\n')
signature.update(paired_cases_per_wind=200,selected_case_ids=sorted(selected),
    initial_2000_case_plan_reduced_by_user=True,source_cache='work/ascents',
    reduced_elapsed_seconds=time.monotonic()-start,
    final_wind_sha256={str(m):sha(ROOT/f'scenarios/{m}fts/inputs/wind-cases.csv') for m in [20,25]})
(ROOT/'results/engine.json').write_text(json.dumps(signature,indent=2)+'\n')
print('Completed 200 paired flights per wind; 800 stage trajectories in total.',flush=True)
