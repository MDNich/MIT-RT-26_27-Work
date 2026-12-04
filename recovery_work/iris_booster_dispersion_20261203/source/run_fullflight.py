"""Run native launch-to-ground cases, reusing only complete verified worker batches."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import subprocess
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--count',type=int,default=2000)
p.add_argument('--workers',type=int,default=6)
p.add_argument('--rail-length',type=float,default=1.0)
a=p.parse_args()
assert 1<=a.count<=2000 and a.rail_length>0 and 1<=a.workers<=32
jar=Path(os.environ.get('OR_JAR',ROOT/'../../../ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar')).resolve()
work=ROOT/f'work/fullflight-rail{a.rail_length:g}-n{a.count}'
work.mkdir(parents=True,exist_ok=True)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
inputs=json.loads((ROOT/'inputs/provenance.json').read_text())['inputs']
for name,expected in inputs.items():
    assert sha(ROOT/'inputs'/name)==expected, name
signature={'jar_sha256':sha(jar),'source_sha256':sha(ROOT/'source/NativeFullFlight.java'),
           'ensemble_sha256':sha(ROOT/'results/ensemble.csv'),'inputs':inputs,
           'rail_length_m':a.rail_length,'count':a.count,'workers':a.workers}
cache=work/'cache-key.json'
if cache.exists():
    if json.loads(cache.read_text())!=signature:
        raise RuntimeError(f'Cached inputs/engine/options changed. Move {work} aside before rerunning.')
elif any(work.glob('results-*.csv')):
    raise RuntimeError(f'Unverified cached results in {work}. Move that work folder aside before rerunning.')
else:
    cache.write_text(json.dumps(signature,indent=2)+'\n')
quiet=work/'logback.xml';quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac','-cp',str(jar),'-d',str(work),str(ROOT/'source/NativeFullFlight.java')],check=True)
allrows=list(csv.DictReader(open(ROOT/'results/ensemble.csv')))
cases=[r for r in allrows if r['model']=='ork_geometry' and int(r['case_id'])<a.count]
fields=['regime','case_id','wind10_mps','wind_from_rad','aloft_gain','turn_rad']
jobs=[]
started=time.monotonic()
try:
    for worker in range(a.workers):
        rows=cases[worker::a.workers]
        src=work/f'cases-{worker}.csv';dest=work/f'results-{worker}.csv'
        with src.open('w') as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)
        if dest.exists() and len(list(csv.DictReader(dest.open())))==len(rows):
            jobs.append((None,dest,None,len(rows)));continue
        log=(work/f'worker-{worker}.log').open('w')
        cmd=['java','-Xmx3g','-Djava.awt.headless=true',f'-Dlogback.configurationFile={quiet}',
             '-cp',f'{work}:{jar}','NativeFullFlight',str(ROOT),str(src),str(dest),'pruned',str(a.rail_length)]
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        jobs.append((proc,dest,log,len(rows)))
    while True:
        done=sum(max(0,len(dest.read_text().splitlines())-1) if dest.exists() else 0 for _,dest,_,_ in jobs)
        print(f'{done}/{len(cases)} full-flight cases; {time.monotonic()-started:.0f} s elapsed',flush=True)
        active=False
        for proc,dest,log,count in jobs:
            if proc is None:continue
            result=proc.poll()
            if result is None:active=True
            elif result!=0:raise RuntimeError(f'Worker failed, see {dest.parent}; exit {result}')
        if not active:break
        time.sleep(10)
finally:
    for proc,_,log,_ in jobs:
        if proc is not None and proc.poll() is None:proc.terminate()
        if log is not None:log.close()
rows=[]
for _,dest,_,count in jobs:
    chunk=list(csv.DictReader(dest.open()));assert len(chunk)==count;rows.extend(chunk)
rows.sort(key=lambda r:(['light','moderate','breezy'].index(r['regime']),int(r['case_id'])))
assert len({(r['regime'],r['case_id']) for r in rows})==len(cases)
with (ROOT/'results/fullflight.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
summary={'samples_per_regime':a.count,'rail_length_m':a.rail_length,'jar_sha256':hashlib.sha256(jar.read_bytes()).hexdigest(),
         'source_sha256':hashlib.sha256((ROOT/'source/NativeFullFlight.java').read_bytes()).hexdigest(),
         'apogee_prescribed':False,'coordinates':'native east/north in meters relative to URRG pad',
         'stage_handling':'full stack until separation; detached sustainer stopped; booster integrated to ground',
         'regimes':{}}
for regime in ['light','moderate','breezy']:
    group=[r for r in rows if r['regime']==regime]
    ok=[r for r in group if r['outcome']=='complete']
    s={'attempted':len(group),'complete':len(ok),'aborted_or_incomplete':len(group)-len(ok)}
    if ok:
        for field in ['pad_radius_m','apogee_agl_m','landing_time_s','landing_vertical_mps']:
            vals=np.array([float(r[field]) for r in ok]);s[field]={f'p{q}':float(np.percentile(vals,q)) for q in [5,50,95]}
        radius=np.array([np.hypot(float(r['apogee_east_m']),float(r['apogee_north_m'])) for r in ok])
        s['apogee_horizontal_offset_m']={f'p{q}':float(np.percentile(radius,q)) for q in [50,95]}
        assert all(r['ground_hit']=='true' and int(r['deployments'])==2 for r in ok)
    summary['regimes'][regime]=s
(ROOT/'results/fullflight-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2),flush=True)
subprocess.run([os.sys.executable,str(ROOT/'source/check_fullflight.py')],check=True)
