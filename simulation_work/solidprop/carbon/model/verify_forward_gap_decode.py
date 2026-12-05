"""Compare independent decoding with native POST1 at every saved state."""
from pathlib import Path
import sys,json,datetime
import numpy as np
from audit_forward_results import sha
ROOT=Path(__file__).resolve().parents[1]
tag=sys.argv[1];p=ROOT/'runs'/tag
r=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert r['exit_code']==0
assert '*** ERROR ***' not in (p/'case.out').read_text(errors='replace')
for v in r['inputs']:assert sha(p/v['name']).upper()==v['sha256']
m=json.loads((p/'case_metadata.json').read_text());checks=[]
for s in m['sources']:
    src=s['source'];q=ROOT/'validation/forward_gap_decoded'/src
    for ext,h in s['source_binary_sha256'].items():assert sha(ROOT/'runs'/src/('case.'+ext))==h
    native=np.genfromtxt(p/(src+'_gap.csv'),delimiter=',')[:,:5]
    decoded=np.genfromtxt(q/(src+'_gap.csv'),delimiter=',')[:,:5]
    assert native.shape==decoded.shape and np.allclose(native[:,:2],decoded[:,:2],atol=1e-12,rtol=0)
    diff=float(np.max(np.abs(native[:,2:]-decoded[:,2:])));assert diff<1e-12
    checks.append({'source':src,'states':len(np.unique(native[:,0])),'node_state_pairs':len(native),'maximum_displacement_difference_m':diff,'native_csv_sha256':sha(p/(src+'_gap.csv')),'decoded_csv_sha256':sha(q/(src+'_gap.csv'))})
(ROOT/'validation/forward_gap_decoder_native_check.json').write_text(json.dumps({'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'native_postprocessing_run':tag,'native_exit_code':0,'native_errors':0,'checks':checks,'accepted':True},indent=2)+'\n')
print(checks)
