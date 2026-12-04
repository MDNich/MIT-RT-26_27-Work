"""Reconstruct unbonded outer-land clearance from native displaced boundaries."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
tag=sys.argv[1];p=ROOT/'runs'/tag
receipt=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert receipt['exit_code']==0
m=json.loads((p/'case_metadata.json').read_text());result={}
for source in m['sources']:
    name=source['source'];xy={int(n):np.array(v) for n,v in source['node_coordinates_m'].items()}
    a=np.genfromtxt(p/(name+'_gap.csv'),delimiter=',')[:,:4];assert np.isfinite(a).all()
    curve=np.genfromtxt(ROOT/'runs'/name/'joint_history.csv',delimiter=',')[:,:6]
    pressure=-curve[:,1]/(np.pi*.0714375**2)/6894.757293
    rows=[]
    for tm in np.unique(a[:,0]):
        current=a[a[:,0]==tm];deformed={int(n):xy[int(n)]+np.array([ux,uy]) for _,n,ux,uy in current}
        cf=np.array([deformed[n] for n in source['carbon_boundary_nodes']]);cf=cf[np.argsort(cf[:,1])]
        al=[np.array([deformed[n] for n in edge]) for edge in source['aluminium_boundary_edges']]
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
        gap,y=min(gaps);rows.append([float(tm),float(np.interp(tm,curve[:,0],pressure)),gap*1000,y*1000])
    rows=np.array(rows);closed=np.flatnonzero(rows[:,2]<=0);idx=int(closed[0]) if len(closed) else None
    at850=np.flatnonzero(rows[:,1]>=850);at850=int(at850[0]) if len(at850) else None
    result[name]={'evidence':'Native displacement readback plus independent piecewise-linear boundary intersection',
        'gap_history_columns':['load_time','equivalent_axial_psi','minimum_unbonded_land_gap_mm','deformed_axial_coordinate_mm'],
        'gap_history':rows.tolist(),'first_closure_bracket_equivalent_psi':rows[max(0,idx-1):idx+1,1].tolist() if idx is not None else None,
        'last_valid_load_time':float(rows[max(0,idx-1),0]) if idx is not None else float(rows[-1,0]),
        'minimum_gap_at_first_850_state_mm':float(rows[at850,2]) if at850 is not None else None,
        'positive_clearance_at_850_reference':bool(rows[at850,2]>0) if at850 is not None else None,
        'minimum_gap_at_last_state_mm':float(rows[-1,2]),
        'interpretation':'Omitted-contact model loses physical applicability after first closure; negative gap is penetration in the approximation, not physical material failure.'}
(ROOT/'validation/ring_unbonded_gap_audit.json').write_text(json.dumps({'readback_run':tag,'cases':result},indent=2)+'\n')
for k,v in result.items():print(k,'850 psi gap mm',v['minimum_gap_at_first_850_state_mm'],'first closure psi bracket',v['first_closure_bracket_equivalent_psi'])
