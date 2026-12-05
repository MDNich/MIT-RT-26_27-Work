"""Independent radial clearance from native 3D displaced boundary nodes.

Surface interpolation is performed in deformed (arc length, axial coordinate),
not by comparing displacements at unrelated original axial positions. This is
an applicability screen for the omitted contact, not a native contact solve.
"""
from pathlib import Path
import json,sys
import numpy as np
from scipy.interpolate import LinearNDInterpolator
from audit_forward_results import sha,shape_tri
ROOT=Path(__file__).resolve().parents[1]
# Sample vertices, edge midpoints and interior of each quadratic metal triangle.
SAMPLE=[np.eye(3)[i] for i in range(3)]+[np.array(v) for v in [(0,.5,.5),(.5,0,.5),(.5,.5,0),(1/3,1/3,1/3)]]
N=np.array([shape_tri(l)[0] for l in SAMPLE])
def clearance(xyz,s):
    c=np.array([xyz[int(n)] for n in s['carbon_nodes']]);theta=np.clip(np.arctan2(c[:,1],c[:,0]),0,np.pi/8)
    points=np.c_[theta*.07366,c[:,2]];f=LinearNDInterpolator(points,np.linalg.norm(c[:,:2],axis=1))
    a=np.array([[xyz[int(n)] for n in face] for face in s['aluminium_surface_tri6']]);q=np.einsum('pn,eni->epi',N,a).reshape(-1,3)
    tq=np.clip(np.arctan2(q[:,1],q[:,0]),0,np.pi/8);g=f(np.c_[tq*.07366,q[:,2]])-np.linalg.norm(q[:,:2],axis=1)
    assert np.isfinite(g).all(),('Clearance query outside carbon domain',np.sum(~np.isfinite(g)))
    i=int(np.argmin(g));return float(g[i]),q[i].tolist()
def main(tag):
    p=ROOT/'runs'/tag;receipt=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert receipt['exit_code']==0
    for row in receipt['inputs']:assert sha(p/row['name']).upper()==row['sha256']
    out=(p/'case.out').read_text(errors='replace');assert '*** ERROR ***' not in out
    m=json.loads((p/'case_metadata.json').read_text())
    result=audit_sources(p,m)
    (ROOT/'validation/forward_unbonded_gap_audit.json').write_text(json.dumps({'readback_run':tag,'cases':result},indent=2)+'\n')
def audit_sources(p,m):
    result={}
    for s in m['sources']:
        name=s['source'];xyz={int(n):np.array(v) for n,v in s['node_coordinates_m'].items()}
        for ext,h in s['source_binary_sha256'].items():assert sha(ROOT/'runs'/name/('case.'+ext))==h
        assert sha(ROOT/'runs'/name/'joint_history.csv')==s['source_history_sha256']
        initial,_=clearance(xyz,s);assert abs(initial*1000-s['initial_bondline_mm'])<1e-5
        a=np.genfromtxt(p/(name+'_gap.csv'),delimiter=',')[:,:5];assert np.isfinite(a).all()
        hist=np.genfromtxt(ROOT/'runs'/name/'joint_history.csv',delimiter=',')[:,:6]
        assert np.allclose(np.unique(a[:,0]),hist[:,0],atol=1e-12,rtol=0)
        pressure=-hist[:,1]*16/(np.pi*.0714375**2)/6894.757293;rows=[]
        for k,tm in enumerate(np.unique(a[:,0])):
            u={int(n):np.array([ux,uy,uz]) for _,n,ux,uy,uz in a[a[:,0]==tm]}
            g,pos=clearance({n:v+u[n] for n,v in xyz.items()},s)
            rows.append([float(tm),float(pressure[k]),g*1000,*[x*1000 for x in pos]])
        rows=np.array(rows);closed=np.flatnonzero(rows[:,2]<=0);k=int(closed[0]) if len(closed) else None
        last={int(n):np.array([ux,uy,uz]) for _,n,ux,uy,uz in a[a[:,0]==max(a[:,0])]}
        ref={int(n):np.array([ux,uy,uz]) for n,ux,uy,uz in np.genfromtxt(ROOT/'runs'/name/'node_last.csv',delimiter=',')[:,:4]}
        diff=max(float(np.max(np.abs(v-ref[n]))) for n,v in last.items());assert diff<1e-12
        ix=np.flatnonzero(pressure>=850);ix=int(ix[0]) if len(ix) else None
        result[name]={'evidence':'Native displacement readback with independent deformed cylindrical-surface interpolation','initial_clearance_mm_verified':initial*1000,'source_hashes_verified':True,'last_displacement_readback_max_difference_m':diff,'gap_history_columns':['load_time','equivalent_axial_psi','minimum_gap_mm','X_mm','Y_mm','Z_mm'],'gap_history':rows.tolist(),'first_closure_bracket_equivalent_psi':rows[max(0,k-1):k+1,1].tolist() if k is not None else None,'last_valid_load_time':float(rows[max(0,k-1),0]) if k is not None else float(rows[-1,0]),'minimum_gap_at_first_850_state_mm':float(rows[ix,2]) if ix is not None else None,'minimum_gap_at_last_state_mm':float(rows[-1,2]),'interpretation':'Stop physical interpretation before first unbonded-tip contact closure; no physical capacity from a computed tail.'}
        print(name,'gap at 850',result[name]['minimum_gap_at_first_850_state_mm'],'closure',result[name]['first_closure_bracket_equivalent_psi'])
    return result
if __name__=='__main__':main(sys.argv[1])
