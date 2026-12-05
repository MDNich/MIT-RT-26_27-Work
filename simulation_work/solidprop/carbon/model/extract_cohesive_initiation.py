"""Read native cohesive integration-point SS/SD; separate initiation from SEND.

The native nonlinear result records copy integration-point values to their corner
slots. INTER204 triangles have three independent records; INTER202 has two.
No nodal extrapolation/averaging is used to identify initiation. Final native
ETABLE averages verify record interpretation, using the checked reporting
convention for each element type.
"""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from ansys.mapdl import reader
ROOT=Path(__file__).resolve().parents[1]
AREA=np.pi*.0714375**2
KN=20e6/(.02*25e-6);KT=25e6/(.02*60e-6)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def extract(tag):
 p=ROOT/'runs'/tag;dest=ROOT/'validation/cohesive_initiation'/f'{tag}.json'
 if dest.exists():
  old=json.loads(dest.read_text());assert old['RST_sha256']==sha(p/'case.rst')
  assert old['mesh_sha256']==sha(p/'mesh.json') and old['history_sha256']==sha(p/'joint_history.csv')
  terminal=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert terminal['exit_code']==0
  for item in terminal['inputs']:assert sha(p/item['name']).upper()==item['sha256']
  return old
 m=json.loads((p/'case_metadata.json').read_text());mesh=json.loads((p/'mesh.json').read_text());terminal=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert terminal['exit_code']==0
 for a in terminal['inputs']:assert sha(p/a['name']).upper()==a['sha256']
 r=reader.read_binary(p/'case.rst');rstsha=sha(p/'case.rst');a=np.genfromtxt(p/'joint_history.csv',delimiter=',')[:,:6]
 assert len(r.time_values)==len(a) and np.max(abs(r.time_values-a[:,0]))<1e-10
 eids=np.array([e['element'] for e in mesh['cohesive']]);ncomp=3 if tag.startswith('forward') else 2;npoint=3 if ncomp==3 else 2;ncorner=8 if ncomp==3 else 4
 factor=16 if ncomp==3 else 1;press=-a[:,1]*factor/AREA/6894.757293;history=[];lawerror=0.;maxlambda=np.zeros((len(eids),npoint));final=None
 for k,t in enumerate(r.time_values):
  en,sd,_=r.element_solution_data(k,datatype='EEL');ens,ss,_=r.element_solution_data(k,datatype='ENS');assert np.array_equal(en,ens)
  ix=np.searchsorted(en,eids);assert np.array_equal(en[ix],eids)
  d=np.array([sd[i].reshape(ncorner,ncomp)[:npoint] for i in ix],dtype=float)
  sparse_zero=[]
  for j,i in enumerate(ix):
   if ss[i] is None:
    # The native binary suppresses all-zero stress records after complete
    # opening separation. Require every point to exceed final separation;
    # native final ETABLE zero values provide a separate check below.
    complete=(d[j,:,0]/25e-6)**2+np.sum((d[j,:,1:]/60e-6)**2,axis=1)
    assert np.all(d[j,:,0]>=0) and np.all(complete>=1),('Unexpected missing traction',tag,k,int(en[i]))
    sparse_zero.append(np.zeros((npoint,ncomp)))
   else:sparse_zero.append(ss[i].reshape(ncorner,ncomp)[:npoint])
  s=np.array(sparse_zero,dtype=float)
  # Tensile opening and shear activate damage. Compression retains normal
  # stiffness; the native uniform-patch verification checks this explicitly.
  trial=d*np.array([KN]+[KT]*(ncomp-1));active=trial.copy();actual=s.copy()
  active[:,:,0]=np.where(d[:,:,0]>0,active[:,:,0],0);actual[:,:,0]=np.where(d[:,:,0]>0,actual[:,:,0],0)
  denom=np.sum(active**2,axis=2);nativeD=1-np.sum(actual*active,axis=2)/np.maximum(denom,1e-30)
  nativeD=np.where(denom>1,nativeD,0)
  idx=np.sqrt((np.maximum(d[:,:,0],0)/.5e-6)**2+np.sum((d[:,:,1:]/1.2e-6)**2,axis=2))
  maxlambda=np.maximum(maxlambda,idx);expected=np.clip((1-1/np.maximum(maxlambda,1e-30))/.98,0,1)
  eligible=denom>1e4
  lawerror=max(lawerror,float(np.max(abs(nativeD[eligible]-expected[eligible]))) if eligible.any() else 0)
  ie,ip=np.unravel_index(np.argmax(nativeD),nativeD.shape)
  history.append({'time':float(t),'equivalent_axial_psi':float(press[k]),'maximum_native_stiffness_loss':float(nativeD[ie,ip]),'maximum_initiation_index':float(idx.max()),'element_at_maximum_loss':int(eids[ie]),'integration_point':int(ip+1),'normal_jump_m':float(d[ie,ip,0]),'tangential_jump_m':float(np.linalg.norm(d[ie,ip,1:]))})
  final=np.array([np.zeros((ncorner,ncomp)) if ss[i] is None else ss[i].reshape(ncorner,ncomp) for i in ix],dtype=float)
 # INTER204 ETABLE averages distinct physical corner nodes. At a tied crack-front edge,
 # opposite faces may share nodes, so this is not an equal three-point mean.
 # Preserve the integration-point values above for initiation; only reproduce
 # the native reporting convention here.
 averages=[]
 for e,values in zip(mesh['cohesive'],final):
  if ncomp==3:
   _,unique=np.unique(e['nodes'][:ncorner],return_index=True)
   averages.append(values[unique].mean(axis=0))
  else:
   # Retain the independently verified two-point INTER202 convention.
   averages.append(values[:2].mean(axis=0))
 native=np.genfromtxt(p/'interface_last.csv',delimiter=',')[:,:ncomp+1];assert np.array_equal(native[:,0].astype(int),eids)
 diff=float(np.max(abs(np.array(averages)-native[:,1:])));assert diff<1e-4,('Native ETABLE agreement',tag,diff)
 onset=next((i for i,h in enumerate(history) if h['maximum_native_stiffness_loss']>1e-4),None)
 criterion=next((i for i,h in enumerate(history) if h['maximum_initiation_index']>1+1e-4),None)
 assert onset==criterion,('Native stiffness reduction vs independent separation threshold',tag,onset,criterion)
 # Full path consistency is diagnostic: later mixed unloading may use a
 # different history projection. Initiation is required to agree independently.
 firstenergy=next((i for i,row in enumerate(a) if row[3]>1e-8),None)
 result={'run':tag,'evidence':'Native MAPDL integration-point SS/SD decoded independently; final traction averages checked against native ETABLE CSV','RST_sha256':rstsha,'mesh_sha256':sha(p/'mesh.json'),'history_sha256':sha(p/'joint_history.csv'),'raw_ENS_EEL_record_layout':f'{npoint} independent integration points copied to {ncorner} corner slots; {ncomp} local components','native_ETABLE_max_traction_difference_Pa':diff,'initiation_stiffness_loss_tolerance':1e-4,'separation_criterion_and_native_traction_onset_agree':True,'first_initiation_time':history[onset]['time'] if onset is not None else None,'first_initiation_equivalent_psi':float(press[onset]) if onset is not None else None,'initiation_bracket_psi':press[max(onset-1,0):onset+1].tolist() if onset is not None else None,'legacy_first_positive_SEND_DAMAGE_psi':float(press[firstenergy]) if firstenergy is not None else None,'maximum_full_path_damage_law_difference':lawerror,'native_history':history,'not_a_physical_failure_pressure':True}
 assert rstsha==sha(p/'case.rst');dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 tags=sys.argv[1:]
 if tags==['--main-cases']:
  no=json.loads((ROOT/'validation/ring_revision_results.json').read_text());fw=json.loads((ROOT/'validation/forward_ring_registry.json').read_text())
  tags=[r['run'] for r in no['primary_cases']+no['controls'] if 'pilot' not in r['run']]+fw['primary_cases']+fw['selected_controls']
 for tag in tags:
  q=extract(tag);print(tag,q['initiation_bracket_psi'],'legacy energy',q['legacy_first_positive_SEND_DAMAGE_psi'],'law diff',q['maximum_full_path_damage_law_difference'],flush=True)
