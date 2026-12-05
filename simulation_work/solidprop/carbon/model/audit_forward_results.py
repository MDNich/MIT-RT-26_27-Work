"""Audit native forward-ring results and an independent quadratic-mesh balance."""
from pathlib import Path
import json,sys,hashlib,re
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
AREA=np.pi*.0714375**2
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

def shape_tet(l):
    dl=np.array([[-1.,-1,-1],[1,0,0],[0,1,0],[0,0,1]])
    return np.array([(4*l[i]-1)*dl[i] for i in range(4)]+[4*(l[i]*dl[j]+l[j]*dl[i]) for i,j in [(0,1),(1,2),(2,0),(0,3),(1,3),(2,3)]])

def shape_tri(l):
    dl=np.array([[-1.,-1],[1,0],[0,1]])
    return np.array([x*(2*x-1) for x in l]+[4*l[i]*l[j] for i,j in [(0,1),(1,2),(2,0)]]),np.array([(4*l[i]-1)*dl[i] for i in range(3)]+[4*(l[i]*dl[j]+l[j]*dl[i]) for i,j in [(0,1),(1,2),(2,0)]])

def mesh_audit(p,m,mesh,pilot):
    xyz={int(n):np.array(v) for n,v in mesh['nodes_m'].items()}
    cells=np.array([[xyz[n] for n in row[2:]] for row in mesh['continuum']]);mats=np.array([row[1] for row in mesh['continuum']])
    quad=[(np.full(4,.25),-.8/6)]+[(np.array([.5 if j==i else 1/6 for j in range(4)]),.45/6) for i in range(4)]
    volume=np.zeros(len(cells));mindet=float('inf')
    for l,w in quad:
        J=np.einsum('eni,nj->eij',cells,shape_tet(l));det=np.linalg.det(J);mindet=min(mindet,float(det.min()));volume+=w*det
    # Either legal tetrahedron orientation is allowed, but orientations must agree.
    assert np.all(volume>0) and mindet>0, (float(volume.min()),mindet)
    volumes={str(i):float(abs(volume[mats==i].sum())*1e9) for i in range(1,5)}
    errors={i:abs(v/m['domain_CAD_volumes_mm3'][i]-1) for i,v in volumes.items()}
    assert max(errors.values())<.005,errors
    pairs=[(0,4),(1,5),(2,6),(3,7),(8,12),(9,13),(10,14),(11,15)]
    for row in mesh['cohesive']:
        ids=row['nodes'];assert ids[2]==ids[3]==ids[10] and ids[6]==ids[7]==ids[14]
        assert all(np.linalg.norm(xyz[row['nodes'][i]]-xyz[row['nodes'][j]])<1e-12 for i,j in pairs)
    last=np.genfromtxt(p/'node_last.csv',delimiter=',')[:,:4]
    u={int(n):np.array(v) for n,*v in last}
    deformed=np.array([[xyz[n]+u[n] for n in row[2:]] for row in mesh['continuum']])
    minratio=float('inf')
    for l,w in quad:
        D=shape_tet(l)
        initial=np.linalg.det(np.einsum('eni,nj->eij',cells,D))
        current=np.linalg.det(np.einsum('eni,nj->eij',deformed,D))
        minratio=min(minratio,float(np.min(current/initial)))
    assert minratio>0,('Inverted deformed continuum',minratio)
    result={'minimum_deformed_to_initial_Jacobian_ratio':minratio,'quadratic_volume_mm3':volumes,'volume_relative_errors_against_CAD':errors,
            'quadratic_volume_Jacobian_sign_consistent':True,'initial_cohesive_node_pairs_coincident':True,
            'native_sector_times_16_volume_relative_error':abs(m['aluminium_sector_CAD_volume_mm3']*16/m['native_aluminium_full_volume_mm3']-1)}
    if pilot:
        last=np.genfromtxt(p/'node_last.csv',delimiter=',')[:,:4]
        u={int(n):np.array(v) for n,*v in last};forces=np.zeros(3);lipforce=np.zeros(3);surfacearea=0.
        # Independent integration of the elastic branch of the supplied BILI law
        # from native displacements. Does not use native reaction/traction values.
        kn=20e6/(.02*25e-6);kt=25e6/(.02*60e-6)
        for e in mesh['cohesive']:
            ids=e['nodes'];lo=[ids[i] for i in [0,1,2,8,9,11]];hi=[ids[i] for i in [4,5,6,12,13,15]]
            points=np.array([xyz[n] for n in lo]);jump=np.array([u[b]-u[a] for a,b in zip(lo,hi)])
            for l in [np.array([2/3,1/6,1/6]),np.array([1/6,2/3,1/6]),np.array([1/6,1/6,2/3])]:
                N,D=shape_tri(l);J=points.T@D;normal=np.cross(J[:,0],J[:,1]);da=np.linalg.norm(normal)/6;normal/=np.linalg.norm(normal)
                du=N@jump;dn=np.dot(du,normal);traction=kn*dn*normal+kt*(du-dn*normal)
                forces+=traction*da;surfacearea+=da
                if abs(normal[2])>.9:lipforce+=traction*da
        hist=np.genfromtxt(p/'joint_history.csv',delimiter=',')[:,:6];rf=hist[-1,1]
        err=abs(abs(forces[2])/abs(rf)-1)
        result.update(independent_elastic_interface_force_sector_N=forces.tolist(),native_loaded_reaction_sector_N=float(rf),
                      independent_interface_force_relative_difference=float(err),interface_area_sector_mm2=float(surfacearea*1e6),
                      lip_fraction_of_independent_axial_transfer=float(lipforce[2]/forces[2]))
        assert err<.03,result
    return result

def audit(tag):
    p=ROOT/'runs'/tag;terminal=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'))
    assert terminal['exit_code']==0,tag
    for row in terminal['inputs']:assert sha(p/row['name']).upper()==row['sha256']
    m=json.loads((p/'case_metadata.json').read_text());mesh=json.loads((p/'mesh.json').read_text())
    if 'shape_check_policy' in m:
        count=float((p/'continuum_shape_check.csv').read_text().strip())
        assert count==0,('Native solid shape-error flags',tag,count)
        patch=ROOT/'runs/forward_czm_patch_002'
        assert json.loads((patch/'terminal.json').read_text(encoding='utf-8-sig'))['exit_code']==0
        assert abs(float((patch/'patch.csv').read_text())/5e-8-1)<1e-12
    out=(p/'case.out').read_text(errors='replace');assert 'Ansys MAPDL 2026 R1.02' in out and '*** ERROR ***' not in out
    warning_types=Counter()
    for chunk in re.split(r'\*\*\* WARNING \*\*\*[^\n]*\n',(p/'case.err').read_text(errors='replace'))[1:]:
        message=' '.join(chunk.split('***')[0].split())
        message=re.sub(r'\b\d+(?:\.\d+)?(?:E[+-]?\d+)?\b','#',message,flags=re.I)
        warning_types[message]+=1
    allowed_prefixes=('Tetrahedron element # has an angle between adjacent edges','Tetrahedron element # has an aspect ratio',
        'Deactivation of element shape checking is not recommended.','Element # has coincident corner nodes.',
        'ESEL option on check has unselected all valid elements.','Element shape errors, if any, are currently shown as warnings only.',
        'InterWedge element # has a midside node on a zero length edge.','Previous testing revealed that # of the # selected elements violate shape warning limits.')
    if tag=='forward_5_al_pilot_002':
        allowed_prefixes+=('No shape testing has been performed on # of the # selected elements.',)
    unknown=[w for w in warning_types if not w.startswith(allowed_prefixes)]
    assert not unknown,('Review unexpected native warnings before acceptance',tag,unknown)
    a=np.genfromtxt(p/'joint_history.csv',delimiter=',')[:,:6]
    assert np.isfinite(a).all() and len(a)>=2 and np.all(np.diff(a[:,0])>0) and abs(a[-1,0]-1)<1e-9
    balance=np.max(np.abs(a[:,1]+a[:,2])/np.maximum(abs(a[:,1]),1));assert balance<1e-4
    pressure=-a[:,1]*16/AREA/6894.757293;ids=np.flatnonzero(a[:,3]>1e-8);onset=int(ids[0]) if len(ids) else None
    pilot='pilot' in tag
    if pilot:assert not len(ids)
    at850=np.flatnonzero(pressure>=850)
    check=mesh_audit(p,m,mesh,pilot)
    correction_path=ROOT/'validation/cohesive_initiation'/f'{tag}.json'
    correction=json.loads(correction_path.read_text()) if correction_path.exists() else None
    if correction:assert correction['RST_sha256']==sha(p/'case.rst')
    result={'run':tag,'evidence':'Native MAPDL 3D local effective-laminate model','exit_code':0,'native_errors':0,
       'acceptance_scope':'Superseded small-load diagnostic only' if tag=='forward_5_al_pilot_002' else 'Numerical checks passed; physical interpretation still requires clearance/material limits',
       'native_shape_exception':m.get('shape_check_policy','Earlier diagnostic pilot; no explicit native continuum-only CHECK'),
       'input_hashes_verified':True,'source_CAD_sha256':m['native_CAD_sha256'],'sector_multiplier':16,
       'mode':m['mode'],'bondline_mm':m['bondline_mm'],'local_CF_ID_mm':m['local_CF_ID_mm'],'maximum_pull_mm':m['maximum_pull_mm'],
       'states':len(a),'nodes':m['native_nodes'],'elements_continuum':len(mesh['continuum']),'cohesive_elements':m['cohesive_elements'],
       'initiation_audit_status':'Native traction/separation audited' if correction else 'Pending; SEND energy is not an initiation flag',
       'first_damage_equivalent_psi':correction['first_initiation_equivalent_psi'] if correction else None,
       'damage_onset_bracket_psi':correction['initiation_bracket_psi'] if correction else None,
       'legacy_first_positive_damage_energy_equivalent_psi':float(pressure[onset]) if onset is not None else None,
       'raw_path_peak_equivalent_psi':float(max(pressure)),'maximum_relative_axial_reaction_imbalance':float(balance),
       'full_ring_initial_stiffness_kN_per_mm':float(-a[0,1]*16/(a[0,0]*m['maximum_pull_mm'])/1000),
       'legacy_positive_damage_energy_at_first_850_state':bool(a[int(at850[0]),3]>1e-8) if len(at850) else None,
       'native_warning_count':out.count('*** WARNING ***'),'reviewed_warning_types':dict(warning_types),'mesh_and_pilot_checks':check,
       'physical_burst_established':False,'gap_applicability_audit':'Pending for main cases; no physical tail capacity inferred'}
    gap_path=ROOT/'validation/forward_unbonded_gap_audit.json'
    if gap_path.exists():
        gap=json.loads(gap_path.read_text())['cases'].get(tag)
        if gap:
            result['omitted_contact_applicability']=gap
            result['gap_applicability_audit']='Completed native-field clearance reconstruction; interpret only the positive-clearance prefix'
    return result

if __name__=='__main__':
    tags=sys.argv[1:]
    if not tags:tags=[p.name for p in (ROOT/'runs').glob('forward_*') if (p/'joint_history.csv').exists() and 'post' not in p.name]
    rows=[]
    for tag in tags:
        r=audit(tag);rows.append(r);print(tag,'onset',r['first_damage_equivalent_psi'],'peak',r['raw_path_peak_equivalent_psi'],'balance',r['maximum_relative_axial_reaction_imbalance'])
    (ROOT/'validation/forward_ring_results.json').write_text(json.dumps({'cases':rows,'surrogate_material_laws':True},indent=2)+'\n')
