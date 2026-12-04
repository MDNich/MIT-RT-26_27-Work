"""Reconstruct unbonded outer-land clearance from native displaced boundaries."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()
def clearance(xy,source):
    cf=np.array([xy[n] for n in source['carbon_boundary_nodes']]);cf=cf[np.argsort(cf[:,1])]
    al=[np.array([xy[n] for n in edge]) for edge in source['aluminium_boundary_edges']]
    query=sorted({float(y) for y in cf[:,1]}|{float(y) for edge in al for y in edge[:,1] if cf[0,1]<=y<=cf[-1,1]})
    gaps=[]
    for y in query:
        if not cf[0,1]<=y<=cf[-1,1]:continue
        rr=[]
        for p0,p1 in al:
            if min(p0[1],p1[1])-1e-12<=y<=max(p0[1],p1[1])+1e-12 and abs(p1[1]-p0[1])>1e-12:
                rr.append(p0[0]+(y-p0[1])*(p1[0]-p0[0])/(p1[1]-p0[1]))
        if rr:gaps.append((float(np.interp(y,cf[:,1],cf[:,0]))-max(rr),y))
    assert gaps
    return min(gaps)
tag=sys.argv[1];p=ROOT/'runs'/tag
receipt=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert receipt['exit_code']==0
for item in receipt['inputs']:assert sha(p/item['name']).upper()==item['sha256']
m=json.loads((p/'case_metadata.json').read_text());result={}
for source in m['sources']:
    name=source['source'];xy={int(n):np.array(v) for n,v in source['node_coordinates_m'].items()}
    for ext,expected in source['source_binary_sha256'].items():assert sha(ROOT/'runs'/name/('case.'+ext))==expected
    assert sha(ROOT/'runs'/name/'joint_history.csv')==source['source_history_sha256']
    initial,_=clearance(xy,source)
    assert abs(initial*1000-source['initial_bondline_mm'])<1e-5,'Initial cylindrical clearance must match prescribed gap'
    a=np.genfromtxt(p/(name+'_gap.csv'),delimiter=',')[:,:4];assert np.isfinite(a).all()
    curve=np.genfromtxt(ROOT/'runs'/name/'joint_history.csv',delimiter=',')[:,:6]
    assert np.allclose(np.unique(a[:,0]),curve[:,0],rtol=0,atol=1e-12)
    pressure=-curve[:,1]/(np.pi*.0714375**2)/6894.757293
    rows=[]
    for tm in np.unique(a[:,0]):
        current=a[a[:,0]==tm];deformed={int(n):xy[int(n)]+np.array([ux,uy]) for _,n,ux,uy in current}
        gap,y=clearance(deformed,source);rows.append([float(tm),float(np.interp(tm,curve[:,0],pressure)),gap*1000,y*1000])
    rows=np.array(rows);closed=np.flatnonzero(rows[:,2]<=0);idx=int(closed[0]) if len(closed) else None
    last={int(n):np.array([ux,uy]) for _,n,ux,uy in a[a[:,0]==max(a[:,0])]}
    reference={int(n):np.array([ux,uy]) for n,ux,uy in np.genfromtxt(ROOT/'runs'/name/'node_last.csv',delimiter=',')[:,:3]}
    difference=max(float(np.max(np.abs(u-reference[n]))) for n,u in last.items());assert difference<1e-12
    at850=np.flatnonzero(rows[:,1]>=850);at850=int(at850[0]) if len(at850) else None
    result[name]={'evidence':'Native displacement readback plus independent piecewise-linear boundary intersection',
        'gap_history_columns':['load_time','equivalent_axial_psi','minimum_unbonded_land_gap_mm','deformed_axial_coordinate_mm'],
        'gap_history':rows.tolist(),'source_hashes_verified':True,'last_displacement_readback_max_difference_m':difference,
        'initial_clearance_mm_verified':initial*1000,'first_closure_bracket_equivalent_psi':rows[max(0,idx-1):idx+1,1].tolist() if idx is not None else None,
        'last_valid_load_time':float(rows[max(0,idx-1),0]) if idx is not None else float(rows[-1,0]),
        'minimum_gap_at_first_850_state_mm':float(rows[at850,2]) if at850 is not None else None,
        'positive_clearance_at_850_reference':bool(rows[at850,2]>0) if at850 is not None else None,
        'minimum_gap_at_last_state_mm':float(rows[-1,2]),
        'interpretation':'Omitted-contact model loses physical applicability after first closure; negative gap is penetration in the approximation, not physical material failure.'}
(ROOT/'validation/ring_unbonded_gap_audit.json').write_text(json.dumps({'readback_run':tag,'cases':result},indent=2)+'\n')
for k,v in result.items():print(k,'850 psi gap mm',v['minimum_gap_at_first_850_state_mm'],'first closure psi bracket',v['first_closure_bracket_equivalent_psi'])
