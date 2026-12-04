"""Independent 2D local bonded-sleeve approximation, with native cohesive elements."""
import json,math
from pathlib import Path
import numpy as np
from prepare_first_solvers import put,ROOT
cfg=json.loads((ROOT/'configs/first_run_assumptions.json').read_text()); m=cfg['material_SI']; th=math.radians(54.73); c=math.cos(th);s=math.sin(th)
# Balanced-angle membrane stiffness, no claim of reconstructing local tow weave.
nu21=m['nu12']*m['E2']/m['E1'];d=1-m['nu12']*nu21
q11=m['E1']/d;q22=m['E2']/d;q12=m['nu12']*m['E2']/d;q66=m['G12']
a11=q11*c**4+2*(q12+2*q66)*s*s*c*c+q22*s**4
a22=q11*s**4+2*(q12+2*q66)*s*s*c*c+q22*c**4
a12=(q11+q22-4*q66)*s*s*c*c+q12*(s**4+c**4)
Eax=a11-a12*a12/a22

def make(tag,mode,nx=80,nt=4,step=.01,npass=2,temperature=25):
 L=.1000125;ov=L/2;t=.0038481
 b=['/BATCH','/TITLE,Idealized sleeve joint: '+mode,'/PREP7','/UNITS,SI','ET,1,182','KEYOPT,1,3,0','ET,2,202','KEYOPT,2,3,0',
 'MP,EX,1,69e9','MP,PRXY,1,.33','MP,ALPX,1,23e-6','MP,ALPY,1,23e-6',
 'MP,EX,2,%.12g'%(372*6.894757293e6),'MP,PRXY,2,.35','MP,ALPX,2,50e-6','MP,ALPY,2,50e-6',
 f'MP,EX,3,{Eax:.12g}',f'MP,EY,3,{m["E3"]:.12g}',f'MP,GXY,3,{m["G31"]:.12g}','MP,PRXY,3,.25','MP,ALPX,3,20e-6','MP,ALPY,3,30e-6',
 'TB,CZM,10,1,,BILI','TBDATA,1,20e6,0.000025,25e6,0.000060,.02,1']
 nid=0;eid=0
 def block(y0,y1,cols,rows,mat):
  nonlocal nid,eid
  ids={}
  for j in range(rows+1):
   for i in range(cols+1):
    nid+=1;ids[i,j]=nid;b.append(f'N,{nid},{L*i/nx:.12g},{y0+(y1-y0)*j/rows:.12g},0')
  b.extend(['TYPE,1',f'MAT,{mat}'])
  for j in range(rows):
   for i in range(cols):
    eid+=1;b.append('E,'+','.join(str(ids[k]) for k in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]))
  return ids
 al=block(-.0055,-.0005,nx//2,nt,1);ep=block(-.0005,0,nx//2,2,2)
 # Two effective plies; for thicker case retain an equal split at mid-wall.
 cf1=block(0,t*npass/2,nx,nt,3);cf2=block(t*npass/2,t*npass,nx,nt,3)
 cz=[]
 def interface(lower,upper,cols,lowrow,label):
  nonlocal eid
  if label==mode:
   b.extend(['TYPE,2','MAT,10'])
   for i in range(cols):
    eid+=1;cz.append(eid);b.append('E,'+','.join(map(str,[lower[i,lowrow],lower[i+1,lowrow],upper[i+1,0],upper[i,0]])))
  else:
   for i in range(cols+1):
    b.extend([f'CP,NEXT,UX,{lower[i,lowrow]},{upper[i,0]}',f'CP,NEXT,UY,{lower[i,lowrow]},{upper[i,0]}'])
 interface(al,ep,nx//2,nt,'epoxy_aluminium')
 interface(ep,cf1,nx//2,2,'cf_epoxy')
 interface(cf1,cf2,nx,nt,'ply_ply')
 fixed=[al[0,j] for j in range(nt+1)]
 loaded=[cf1[nx,j] for j in range(nt+1)]+[cf2[nx,j] for j in range(nt+1) if j>0 or mode=='ply_ply']
 b+=['NSEL,NONE']+[f'NSEL,A,NODE,,{n}' for n in fixed]+['CM,FIXED,NODE','D,ALL,ALL,0','ALLSEL,ALL']
 b+=['NSEL,NONE']+[f'NSEL,A,NODE,,{n}' for n in loaded]+['CM,LOADED,NODE','D,ALL,UY,0','D,ALL,UX,.0005','ALLSEL,ALL']
 b+=['ESEL,NONE']+[f'ESEL,A,ELEM,,{e}' for e in cz]+['CM,COHESIVE,ELEM','ALLSEL,ALL','TREF,25',f'BF,ALL,TEMP,{temperature}',
 'FINISH','/SOLU','ANTYPE,STATIC','NLGEOM,ON','NROPT,FULL','LNSRCH,ON','NEQIT,50','AUTOTS,ON',f'DELTIM,{step},{step/100},{step}','TIME,1','OUTRES,ALL,ALL','SOLVE','FINISH','/POST1','SET,LAST','*GET,nsets,ACTIVE,0,SET,NSET','*CFOPEN,joint_history,csv','SET,FIRST','*DO,ii,1,nsets','*GET,tm,ACTIVE,0,SET,TIME','CMSEL,S,LOADED','*GET,nn,NODE,0,COUNT','fr=0','nd=0','*DO,j,1,nn','nd=NDNEXT(nd)','*GET,rf,NODE,nd,RF,FX','fr=fr+rf','*ENDDO','CMSEL,S,FIXED','*GET,nn,NODE,0,COUNT','fr0=0','nd=0','*DO,j,1,nn','nd=NDNEXT(nd)','*GET,rf,NODE,nd,RF,FX','fr0=fr0+rf','*ENDDO','ALLSEL,ALL','CMSEL,S,COHESIVE','ETABLE,ERAS','ETABLE,TN,SS,X','ETABLE,TT,SS,XY','ETABLE,DN,SD,X','ETABLE,DT,SD,XY','ETABLE,DMGEN,SEND,DAMAGE','*GET,mx,ELEM,0,NUM,MIN','dmgmax=0','tnmax=0','ttmax=0','*GET,nn,ELEM,0,COUNT','ee=0','*DO,j,1,nn','ee=ELNEXT(ee)','*GET,dd,ELEM,ee,ETAB,DMGEN','*GET,tn,ELEM,ee,ETAB,TN','*GET,tt,ELEM,ee,ETAB,TT','dmgmax=MAX(dmgmax,dd)','tnmax=MAX(tnmax,tn)','ttmax=MAX(ttmax,ABS(tt))','*ENDDO','*VWRITE,tm,fr,fr0,dmgmax,tnmax,ttmax',"(6(E24.16,','))",'ALLSEL,ALL','*IF,ii,LT,nsets,THEN','SET,NEXT','*ENDIF','*ENDDO','*CFCLOS','CMSEL,S,COHESIVE','ETABLE,REFL','*CFOPEN,interface_last,csv','ee=0','*GET,nn,ELEM,0,COUNT','*DO,j,1,nn','ee=ELNEXT(ee)','*GET,xx,ELEM,ee,CENT,X','*GET,tn,ELEM,ee,ETAB,TN','*GET,tt,ELEM,ee,ETAB,TT','*GET,dn,ELEM,ee,ETAB,DN','*GET,dt,ELEM,ee,ETAB,DT','*GET,de,ELEM,ee,ETAB,DMGEN','*VWRITE,ee,xx,tn,tt,dn,dt,de',"(7(E24.16,','))",'*ENDDO','*CFCLOS','ALLSEL,ALL','FINISH','/EXIT,NOSAVE']
 p=put(tag,'\n'.join(b)+'\n');(p/'case_metadata.json').write_text(json.dumps({'mode':mode,'nx':nx,'through_each_CF_half':nt,'passes':npass,'temperature_C':temperature,'step_max':step,'Eax_Pa':Eax,'unit_depth_m':1,'scope':'idealized plane-stress joint; no hoop/radial pressure'},indent=2)+'\n')

if __name__=='__main__':
 import sys
 mode=sys.argv[1];tag=sys.argv[2]
 nx=int(sys.argv[3]) if len(sys.argv)>3 else 80
 step=float(sys.argv[4]) if len(sys.argv)>4 else .01
 make(tag,mode,nx=nx,step=step)
