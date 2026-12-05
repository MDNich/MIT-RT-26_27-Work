"""Cross-check the decoder against saved native POST1 exports; no new solve."""
from pathlib import Path
import json,datetime
import numpy as np
from ansys.mapdl import reader
from audit_forward_results import sha
ROOT=Path(__file__).resolve().parents[1]
reg=json.loads((ROOT/'validation/forward_ring_registry.json').read_text())
checks=[]
for tag in reg['primary_cases']:
    p=ROOT/'runs'/tag;q=ROOT/'validation/forward_gap_decoded'/tag
    term=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'))
    assert term['exit_code']==0
    for a in term['inputs']:assert sha(p/a['name']).upper()==a['sha256']
    receipt=json.loads((q/'reader_receipt.json').read_text())
    rstsha=sha(p/'case.rst');assert rstsha==receipt['source_RST_sha256']
    r=reader.read_binary(p/'case.rst');nn,u=r.nodal_solution(r.nsets-1,in_nodal_coord_sys=False)
    native=np.genfromtxt(p/'node_last.csv',delimiter=',')[:,:4]
    lookup={int(n):v for n,*v in native}
    assert set(map(int,nn))==set(lookup)
    diff=max(float(np.max(abs(v[:3]-lookup[int(n)]))) for n,v in zip(nn,u))
    assert diff<1e-12
    decoded=np.genfromtxt(q/(tag+'_gap.csv'),delimiter=',')[:,:5]
    times=np.unique(decoded[:,0]);assert np.allclose(times,r.time_values,rtol=0,atol=1e-12)
    final=decoded[abs(decoded[:,0]-r.time_values[-1])<1e-12]
    boundary_diff=max(float(np.max(abs(np.array(v)-lookup[int(n)]))) for _,n,*v in final)
    assert boundary_diff<1e-12 and rstsha==sha(p/'case.rst')
    checks.append({'source':tag,'native_final_time':float(r.time_values[-1]),
                   'native_final_nodes_checked':len(native),'decoded_states':r.nsets,
                   'final_boundary_nodes_checked':len(final),
                   'maximum_native_final_displacement_difference_m':diff,
                   'maximum_decoded_boundary_difference_m':boundary_diff,
                   'source_RST_sha256':rstsha,'native_csv_sha256':sha(p/'node_last.csv'),
                   'decoded_csv_sha256':sha(q/(tag+'_gap.csv'))})
record={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'method':'Full final-state native POST1 nodal exports from all six completed primaries, compared with binary readback and stored boundary histories.',
        'scope':'All decoded state times checked; direct native POST1 displacement comparison is at the final saved state of each primary, not a new all-time native re-export.',
        'additional_native_process_launched':False,'all_time_native_POST1_reexport_performed':False,
        'checks':checks,'accepted':True}
(ROOT/'validation/forward_gap_decoder_native_check.json').write_text(json.dumps(record,indent=2)+'\n')
print('Existing native displacement exports verified:',len(checks))
