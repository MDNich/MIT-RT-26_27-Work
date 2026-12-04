"""Audit sealed native ring-joint evidence, including terminated source paths."""
from pathlib import Path
import hashlib,json,re,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
MAIN=[f'nozzle_{t}_{m}_001' for t in [5,10] for m in ['cf','al','ply']]
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()
def case(tag):
    path=ROOT/'runs'/tag
    if not (path/'terminal.json').exists():return {'run':tag,'status':'pending'}
    src=json.loads((path/'terminal.json').read_text(encoding='utf-8-sig'))
    meta=json.loads((path/'case_metadata.json').read_text())
    for row in src['inputs']:
        assert digest(path/row['name']).upper()==row['sha256']
        assert digest(ROOT/'configs/ring_revision_20261204'/tag/row['name']).upper()==row['sha256']
    readtag=tag if src['exit_code']==0 else tag+'_post';readpath=ROOT/'runs'/readtag
    if not (readpath/'terminal.json').exists():return {'run':tag,'status':'source terminated; read-back pending','source_exit_code':src['exit_code']}
    receipt=json.loads((readpath/'terminal.json').read_text(encoding='utf-8-sig'));assert receipt['exit_code']==0
    out=(readpath/'case.out').read_text(errors='replace')
    errors=int(re.findall(r'NUMBER OF ERROR\s+MESSAGES ENCOUNTERED=\s*(\d+)',out)[-1]);assert errors==0
    a=np.atleast_2d(np.genfromtxt(readpath/'joint_history.csv',delimiter=','))[:,:6]
    assert np.isfinite(a).all() and len(a)>1 and np.all(np.diff(a[:,0])>0)
    assert np.max(a[:,0])<=1+1e-8
    if src['exit_code']==0:assert abs(a[-1,0]-1)<1e-8
    force=-a[:,1];p=force/(math.pi*.0714375**2)/6894.757293
    imbalance=np.abs(a[:,1]+a[:,2])/np.maximum(1,np.abs(a[:,1]))
    ids=np.flatnonzero(a[:,3]>1e-8);onset=int(ids[0]) if len(ids) else None
    ip=int(np.argmax(force));before=np.arange(len(a)) if onset is None else np.arange(onset)
    cross=np.flatnonzero(p>=850);crossidx=int(cross[0]) if len(cross) else None
    nodes=np.atleast_2d(np.genfromtxt(readpath/'node_last.csv',delimiter=','))[:,:3]
    assert np.isfinite(nodes).all() and len(nodes)==meta['native_nodes']
    result={'run':tag,'readback_run':readtag,'status':'completed imposed pull' if src['exit_code']==0 else 'converged prefix of numerical termination',
        'source_exit_code':src['exit_code'],'readback_exit_code':0,'input_hashes_verified':True,'evidence_class':'native MAPDL local approximation',
        'native_errors_readback':errors,'mode':meta['mode'],'bondline_mm':meta['bondline_mm'],'maximum_pull_mm':meta['maximum_pull_mm'],
        'last_converged_time':float(a[-1,0]),'last_pull_mm':float(a[-1,0]*meta['maximum_pull_mm']),'converged_states':len(a),
        'nodes':meta['native_nodes'],'elements_continuum':meta.get('continuum_elements',meta['continuum_triangles']),
        'cohesive_elements':meta['cohesive_elements'],'triangular_elements':meta['continuum_triangles'],
        'max_relative_axial_force_imbalance':float(max(imbalance)),'force_balance_pass':bool(max(imbalance)<.005),
        'first_damage_equivalent_psi':float(p[onset]) if onset is not None else None,
        'damage_onset_bracket_psi':[float(p[max(0,onset-1)]),float(p[onset])] if onset is not None else None,
        'first_damage_pull_mm':float(a[onset,0]*meta['maximum_pull_mm']) if onset is not None else None,
        'peak_equivalent_psi':float(p[ip]),'peak_axial_force_kN':float(force[ip]/1000),
        'initial_axial_stiffness_kN_per_mm':float(force[0]/(meta['maximum_pull_mm']*a[0,0])/1000),
        'reaches_850_equivalent_psi':crossidx is not None,
        'damage_at_first_850_state':bool(a[crossidx,3]>1e-8) if crossidx is not None else None,
        'pull_mm_at_850_interpolated':float(np.interp(850,p[:crossidx+1],a[:crossidx+1,0]*meta['maximum_pull_mm'])) if crossidx is not None else None,
        'physical_burst_established':False,
        'source_warnings':(path/'case.err').read_text(errors='replace')}
    result['raw_path_peak_qualification']='Numerical path maximum; must be limited by omitted-contact clearance audit before physical interpretation'
    gapfile=ROOT/'validation/ring_unbonded_gap_audit.json'
    if gapfile.exists():
        gap=json.loads(gapfile.read_text())['cases'].get(tag)
        if gap:
            valid=a[:,0]<=gap['last_valid_load_time']+1e-12
            result['omitted_contact_applicability']=gap
            result['valid_prefix_peak_equivalent_psi']=float(max(p[valid]))
            result['onset_before_omitted_contact_limit']=bool(onset is None or a[onset,0]<=gap['last_valid_load_time']+1e-12)
            result['onset_interpretation']='No initiation before the model applicability limit' if onset is None else 'Initiation before omitted unbonded contact closes'
    if meta['mode']=='cf_epoxy':
        mesh=json.loads((path/'mesh.json').read_text());xy={int(n):np.array(p) for n,p in mesh['nodes_m'].items()}
        es={e['element']:e for e in mesh['cohesive']};forces={'lip':0.,'cylinder':0.}
        for eid,tn,tt,_ in np.atleast_2d(np.genfromtxt(readpath/'interface_last.csv',delimiter=','))[:,:4]:
            e=es[int(eid)];p0,p1=[xy[n] for n in e['nodes'][:2]];v=p1-p0;length=np.linalg.norm(v);tangent=v/length
            normal=np.array([-tangent[1],tangent[0]]);f=(tn*normal+tt*tangent)*2*math.pi*(p0[0]+p1[0])/2*length
            forces['lip' if abs(tangent[0])>.9 else 'cylinder']+=float(f[1])
        total=sum(forces.values());result['last_state_traction_integration_initial_geometry']={
            'axial_forces_N':forces,'lip_fraction':forces['lip']/total,
            'relative_axial_difference_from_reaction':abs(total/a[-1,2]-1),
            'scope':'Numerical integration check; undeformed interface area, finite-displacement discrepancy expected'}
    return result
def main():
    result={'scope':'Supplied nozzle carrier with 50 mm cylindrical bond and cut-end lip; 5/10-thou local screening',
        'assembly_assumption':'Native nozzle metal preserved; local CFRP inner radius = 71.4375 mm + adhesive thickness',
        'forward_ring_status':'Assembly fit clarification pending; no forward-ring solve',
        'primary_cases':[case(tag) for tag in MAIN],
        'controls':[case(p.name) for p in sorted((ROOT/'runs').glob('nozzle_*')) if ('pilot' in p.name or 'mesh' in p.name or 'time' in p.name) and not p.name.endswith('_post')],
        'interpretation':'Assumed-law damage and equivalent axial load, not physical burst or minimum certified winding count'}
    completed={x['run']:x for x in result['primary_cases']+result['controls'] if 'first_damage_equivalent_psi' in x}
    comparison={}
    for mode in ['al','cf']:
        thin=completed.get(f'nozzle_5_{mode}_001');thick=completed.get(f'nozzle_10_{mode}_001')
        if thin and thick:
            comparison[mode+'_nominal_onset_relative_change_10_vs_5']=thick['first_damage_equivalent_psi']/thin['first_damage_equivalent_psi']-1
            comparison[mode+'_initial_stiffness_relative_change_10_vs_5']=thick['initial_axial_stiffness_kN_per_mm']/thin['initial_axial_stiffness_kN_per_mm']-1
    for kind in ['mesh','time']:
        control=completed.get(f'nozzle_5_al_{kind}_001');base=completed.get('nozzle_5_al_001')
        if control and base:comparison['al_5_'+kind+'_onset_relative_change']=control['first_damage_equivalent_psi']/base['first_damage_equivalent_psi']-1
    result['comparison']=comparison
    (ROOT/'validation/ring_revision_results.json').write_text(json.dumps(result,indent=2)+'\n')
    for r in result['primary_cases']+result['controls']:
        print(r['run'],r['status'],{k:r[k] for k in ['first_damage_equivalent_psi','peak_equivalent_psi','max_relative_axial_force_imbalance'] if k in r})
if __name__=='__main__':main()
