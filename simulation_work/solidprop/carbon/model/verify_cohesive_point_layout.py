"""Verify native SD integration-point layout against nodal jump reconstruction."""
from pathlib import Path
import sys,json
import numpy as np
from ansys.mapdl import reader
from audit_forward_results import shape_tri
ROOT=Path(__file__).resolve().parents[1]
def check(tag):
 p=ROOT/'runs'/tag;r=reader.read_binary(p/'case.rst');mesh=json.loads((p/'mesh.json').read_text());forward=tag.startswith('forward');dim=3 if forward else 2
 nn,uu=r.nodal_solution(0,in_nodal_coord_sys=False);xyz=np.zeros((max(map(int,mesh['nodes_m']))+1,dim));u=np.zeros_like(xyz);u[nn]=uu[:,:dim]
 for n,v in mesh['nodes_m'].items():xyz[int(n)]=v
 eids=np.array([e['element'] for e in mesh['cohesive']]);ids=np.array([e['nodes'] for e in mesh['cohesive']])
 en,d,_=r.element_solution_data(0,datatype='EEL');ix=np.searchsorted(en,eids);assert np.array_equal(en[ix],eids)
 if forward:
  lo=ids[:,[0,1,2,8,9,11]];hi=ids[:,[4,5,6,12,13,15]];raw=np.array([d[i].reshape(8,3)[:3] for i in ix]);calc=[]
  for q in range(3):
   N,D=shape_tri(np.eye(3)[q]*.5+1/6);J=np.einsum('eni,nj->eij',xyz[lo]+.5*(u[lo]+u[hi]),D);normal=np.cross(J[:,:,0],J[:,:,1]);normal/=np.linalg.norm(normal,axis=1)[:,None]
   jump=np.einsum('n,eni->ei',N,u[hi]-u[lo]);dn=np.sum(jump*normal,axis=1);dt=np.sqrt(np.maximum(np.sum(jump**2,axis=1)-dn**2,0));calc.append(np.stack([dn,dt],axis=1))
  calc=np.stack(calc,axis=1);native=np.stack([raw[:,:,0],np.linalg.norm(raw[:,:,1:],axis=2)],axis=2)
 else:
  lo=ids[:,:2];hi=ids[:,[3,2]];pts=xyz[lo]+.5*(u[lo]+u[hi]);tt=pts[:,1]-pts[:,0];tt/=np.linalg.norm(tt,axis=1)[:,None];normal=np.stack([-tt[:,1],tt[:,0]],axis=1);calc=[]
  for q in [-1/np.sqrt(3),1/np.sqrt(3)]:
   jump=np.einsum('n,eni->ei',np.array([(1-q)/2,(1+q)/2]),u[hi]-u[lo]);calc.append(np.stack([np.sum(jump*normal,axis=1),abs(np.sum(jump*tt,axis=1))],axis=1))
  calc=np.stack(calc,axis=1);native=np.array([d[i].reshape(4,2)[:2] for i in ix]);native[:,:,1]=abs(native[:,:,1])
 err=float(np.max(abs(calc-native)));scale=float(np.max(abs(native)));assert err/max(scale,1e-30)<1e-4,(tag,err,scale)
 return {'run':tag,'first_time':float(r.time_values[0]),'maximum_native_SD_vs_nodal_reconstruction_difference_m':err,'relative_to_maximum_first_step_jump':err/scale,'integration_points_per_element':3 if forward else 2,'elements':len(eids)}
if __name__=='__main__':
 rows=[check(tag) for tag in sys.argv[1:]]
 (ROOT/'validation/cohesive_point_layout_checks.json').write_text(json.dumps({'passed':True,'method':'Independent integration of relative native nodal displacements on initial small-load deformed midsurfaces; compare native SD records without extrapolation','cases':rows},indent=2)+'\n');print('Point layouts verified:',len(rows))
