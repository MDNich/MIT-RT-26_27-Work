"""Audit native evidence; no solver launch. Re-run after the finite case list finishes."""
import json,math,hashlib,re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
R=.0714375;P=5860543.699;F=P*math.pi*R**2
JOINT_SOURCES={
 'joint_cf_epoxy_post_002':'joint_cf_epoxy_001',
 'joint_ply_ply_002':'joint_ply_ply_002',
 'joint_epoxy_aluminium_post_001':'joint_epoxy_aluminium_002',
 'joint_cf_mesh_post_001':'joint_cf_mesh_001',
 'joint_al_mesh_001_post':'joint_al_mesh_001',
 'joint_al_time_001_post':'joint_al_time_001',
}

def joint_source(tag):
 source=JOINT_SOURCES[tag]
 term=json.loads((ROOT/'runs'/source/'terminal.json').read_text(encoding='utf-8-sig'))
 partial=source!=tag
 assert term['state']=='exited'
 assert term['exit_code']==(1 if partial else 0)
 if partial:
  deck=(ROOT/'runs'/tag/'model.inp').read_text()
  assert '999999' in deck and '*IF,' in deck
 return {'source_solve':source,'source_exit_code':term['exit_code'],
         'scope':'converged prefix of numerically terminated solve' if partial else 'completed prescribed displacement',
         'physical_burst_established':False}

def csv(p,n):return np.genfromtxt(p,delimiter=',')[:,:n]
def native(tag):
 p=ROOT/'runs'/tag
 r=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'))
 assert r['exit_code']==0,(tag,r)
 for f in r['inputs']:
  fp=p/f['name']
  if not fp.exists():fp=ROOT/'.runtime'/tag/f['name']
  assert hashlib.sha256(fp.read_bytes()).hexdigest().lower()==f['sha256'].lower()
 o=(p/'case.out').read_text(errors='replace')
 assert not re.search(r'\*\*\* ERROR \*\*\*',o),tag
 assert 'SET COMMAND GOT LOAD STEP=' in o or 'LOAD STEP=' in o,tag
 return p, {'warnings':len(re.findall(r'\*\*\* WARNING \*\*\*',o)),'errors':0,'input_hashes_verified':True,'native_result_read_back':True,'exit_code':0}

def main():
 report={'evidence':'Native ACP/MAPDL first-run screening, not validated hardware performance','pressure':[],'thermal':[],'joints':[],'assumptions':'configs/first_run_assumptions.json'}
 for n in [2,4,6]:
  tag='pressure_fine_002' if n==2 else f'pressure_p{n}_003';p,r=native(tag);a=csv(p/'displacement.csv',7);s=csv(p/'ply_stress.csv',5)
  u=(a[:,1]*a[:,4]+a[:,3]*a[:,6])/R;sel=np.isclose(a[:,2],.6096)
  reaction=float((p/'balance.csv').read_text());err=abs(reaction+F)/F;assert err<1e-7
  r.update(run=tag,passes=n,thickness_mm=n*3.8481,mid_reference_radial_displacement_mm=float(u[sel].mean()*1000),mid_fibre_stress_max_MPa=float(s[:,2].max()/1e6),mid_transverse_stress_max_MPa=float(s[:,3].max()/1e6),mid_inplane_shear_absmax_MPa=float(np.abs(s[:,4]).max()/1e6),axial_reaction_N=reaction,expected_end_force_N=F,relative_force_imbalance=err)
  report['pressure'].append(r)
 for tag in ['thermal_001','thermal_mesh_001','thermal_time_001']:
  p,r=native(tag);a=csv(p/'thermal_history.csv',5);i=a[:,1].argmax();assert abs(a[-1,0]-120)<1e-8
  r.update(run=tag,peak_interface_rise_K=float(a[i,1]-25),time_at_peak_s=float(a[i,0]),outer_rise_at_120s_K=float(a[-1,2]-25),last_time_s=float(a[-1,0]),output_sets=len(a))
  report['thermal'].append(r)
 report['thermal_checks']={'mesh_relative_peak_change':abs(report['thermal'][1]['peak_interface_rise_K']/report['thermal'][0]['peak_interface_rise_K']-1),'time_relative_peak_change':abs(report['thermal'][2]['peak_interface_rise_K']/report['thermal'][1]['peak_interface_rise_K']-1)}
 for tag in ['joint_cf_epoxy_post_002','joint_ply_ply_002','joint_epoxy_aluminium_post_001']:
  p=ROOT/'runs'/tag
  p,r=native(p.name);a=csv(p/'joint_history.csv',6);meta=json.loads((p/'case_metadata.json').read_text())
  assert np.isfinite(a).all() and np.all(np.diff(a[:,0])>0)
  r['source_status']=joint_source(tag)
  force=a[:,1];peak=int(force.argmax());eqp=2*force/R/6894.757293
  onset=np.flatnonzero(a[:,3]>1e-8)
  denom=np.maximum(np.abs(force),1);bal=np.max(np.abs(a[:,1]+a[:,2])/denom)
  assert bal<.005, (p.name,bal)
  r.update(run=p.name,metadata=meta,peak_equivalent_axial_pressure_psi=float(eqp[peak]),first_damage_equivalent_pressure_psi=float(eqp[onset[0]]) if len(onset) else None,first_damage_step=float(a[onset[0],0]) if len(onset) else None,peak_step=float(a[peak,0]),max_relative_force_imbalance=float(bal),last_time=float(a[-1,0]),sets=len(a),max_damage_energy_density=float(a[:,3].max()))
  report['joints'].append(r)
 p,check=native('pressure_fine_002')
 a=csv(p/'displacement.csv',7);sel=np.isclose(a[:,2],.6096);u=(a[:,1]*a[:,4]+a[:,3]*a[:,6])/R
 uf=float(u[sel].mean()*1000)
 cp,_=native('pressure_p2_003');ca=csv(cp/'displacement.csv',7);cu=(ca[:,1]*ca[:,4]+ca[:,3]*ca[:,6])/R;uc=float(cu[np.isclose(ca[:,2],.6096)].mean()*1000)
 cs=csv(cp/'ply_stress.csv',5)
 report['pressure_refinement']={'run':'pressure_fine_002','comparison':'full integration, two passes, 576 to 2304 elements','elements':2304,'coarse_mid_radial_displacement_mm':uc,'mid_radial_displacement_mm':uf,'relative_change':abs(uf/uc-1),'fibre_stress_relative_change':abs(report['pressure'][0]['mid_fibre_stress_max_MPa']/(cs[:,2].max()/1e6)-1)}
 report['joint_refinements']=[]
 for tag in ['joint_cf_mesh_post_001','joint_al_mesh_001_post','joint_al_time_001_post']:
  p=ROOT/'runs'/tag
  p,check=native(tag);a=csv(p/'joint_history.csv',6);idx=np.flatnonzero(a[:,3]>1e-8);px=2*a[:,1]/R/6894.757293
  assert np.isfinite(a).all() and np.all(np.diff(a[:,0])>0)
  check['source_status']=joint_source(tag)
  baseline=report['joints'][0 if 'cf_mesh' in tag else 2]['first_damage_equivalent_pressure_psi']
  check.update(run=tag,onset_psi=float(px[idx[0]]) if len(idx) else None,onset_bracket_psi=[float(px[max(0,idx[0]-1)]),float(px[idx[0]])] if len(idx) else None,peak_psi=float(px.max()),max_relative_force_imbalance=float(np.max(abs(a[:,1]+a[:,2])/np.maximum(abs(a[:,1]),1))),relative_onset_change=float(abs(px[idx[0]]/baseline-1)) if len(idx) else None)
  assert check['max_relative_force_imbalance']<.005
  report['joint_refinements'].append(check)
 report['independent_thermal']=json.loads((ROOT/'validation/independent_thermal.json').read_text())
 report['joint_interpretation']='First damage in assumed local models. CF/epoxy and epoxy/Al main solves terminate after damage; converged prefixes only. No physical burst threshold or calibrated minimum pass count.'
 (ROOT/'validation/first_run_results.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
