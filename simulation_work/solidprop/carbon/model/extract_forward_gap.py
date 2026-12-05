"""Decode finished native RST displacements, without launching MAPDL.

Byte-identify source RST and compare all final nodal displacements with native
POST1 CSV before using the decoder for intervening states. Never read an active
writer. Results are native; coordinate decoding and geometric checks are
independent postprocessing.
"""
from pathlib import Path
import json,sys,datetime
import numpy as np
import ansys.mapdl.reader as reader
from audit_forward_results import sha
from prepare_forward_gap_readback import surface_source
from audit_forward_gap import audit_sources
ROOT=Path(__file__).resolve().parents[1]
for tag in sys.argv[1:]:
    src=ROOT/'runs'/tag;dest=ROOT/'validation/forward_gap_decoded'/tag
    assert not dest.exists(),dest
    terminal=json.loads((src/'terminal.json').read_text(encoding='utf-8-sig'));assert terminal['exit_code']==0
    for v in terminal['inputs']:assert sha(src/v['name']).upper()==v['sha256']
    s=surface_source(tag);h=s['source_binary_sha256']['rst'];r=reader.read_binary(src/'case.rst')
    hist=np.genfromtxt(src/'joint_history.csv',delimiter=',')[:,:6]
    assert r.nsets==len(hist) and np.allclose(r.time_values,hist[:,0],atol=1e-12,rtol=0)
    nn,u=r.nodal_solution(r.nsets-1,in_nodal_coord_sys=False)
    ref={int(n):np.array(v) for n,*v in np.genfromtxt(src/'node_last.csv',delimiter=',')[:,:4]}
    assert set(map(int,nn))==set(ref)
    diff=max(float(np.max(np.abs(v[:3]-ref[int(n)]))) for n,v in zip(nn,u));assert diff<1e-12
    ids=sorted(map(int,s['node_coordinates_m']));rows=[]
    for k,tm in enumerate(r.time_values):
        nn,u=r.nodal_solution(k,in_nodal_coord_sys=False)
        lookup={int(n):v[:3] for n,v in zip(nn,u)};assert set(ids).issubset(lookup)
        rows.extend([[float(tm),n,*map(float,lookup[n])] for n in ids])
    assert sha(src/'case.rst')==h
    dest.mkdir(parents=True);np.savetxt(dest/(tag+'_gap.csv'),rows,delimiter=',',fmt='%.16e')
    (dest/'case_metadata.json').write_text(json.dumps({'sources':[s]},indent=2)+'\n')
    result=audit_sources(dest,{'sources':[s]})
    for v in result.values():v['evidence']='Native RST displacement fields decoded with PyMAPDL reader; independent deformed-surface clearance';v['native_POST1_final_all_node_difference_m']=diff
    (dest/'reader_receipt.json').write_text(json.dumps({'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_run':tag,'reader_version':reader.__version__,'reader_API':'nodal_solution(in_nodal_coord_sys=False)','states':r.nsets,'source_RST_sha256':h,'all_final_nodes_match_native_POST1':True,'max_final_displacement_difference_m':diff,'solver_launched':False,'result':result[tag]},indent=2)+'\n')
# Only completed immutable decoded receipts feed the aggregate.
combined={}
for p in (ROOT/'validation/forward_gap_decoded').glob('*/reader_receipt.json'):
    v=json.loads(p.read_text());combined[v['source_run']]=v['result']
(ROOT/'validation/forward_unbonded_gap_audit.json').write_text(json.dumps({'method':'Native RST fields decoded independently and checked against native POST1; no additional solve','cases':combined},indent=2)+'\n')
