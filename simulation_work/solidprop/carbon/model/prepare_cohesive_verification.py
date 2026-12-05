"""Small native verification of initiation/output semantics, not a material sweep."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
tag='cohesive_output_verify_001';dest=ROOT/'configs/ring_revision_20261204'/tag
dest.mkdir(exist_ok=False)
b=['/BATCH','/TITLE,Cohesive output verification: prescribed uniform patches','/PREP7','ET,1,204','ET,2,202','KEYOPT,2,3,1','ET,3,14','KEYOPT,3,2,1','R,1,1000','TB,CZM,1,1,,BILI','TBDATA,1,20e6,25e-6,25e6,60e-6,.02,1','SHPP,OFF']
patches=[];eid=0
for et in [204,202]:
 for mode,normal,tangent in [('opening',1,0),('shear',0,1),('mixed_opening',.6,.8),('compressed_shear',-2,1),('compression',-2,0)]:
  eid+=1;n=100*eid;typeid=1 if et==204 else 2
  if et==204:
   pts=[(0,0,0),(.001,0,0),(0,.001,0),(.0005,0,0),(.0005,.0005,0),(0,.0005,0)]
   for i,p in enumerate(pts,1):
    for off in [0,10]:b.append(f'N,{n+i+off},{p[0]:.12g},{p[1]+eid*.01:.12g},{p[2]:.12g}')
   b += [f'TYPE,{typeid}',f'EN,{eid},'+','.join(str(n+i) for i in [1,2,3,3,11,12,13,13]),'EMORE,'+','.join(str(n+i) for i in [4,5,3,6,14,15,13,16])]
   top=[n+i for i in range(11,17)];ndof='UZ'
  else:
   for i,x in [(1,.070),(2,.071),(11,.070),(12,.071)]:b.append(f'N,{n+i},{x},{eid*.01},0')
   b += [f'TYPE,{typeid}',f'EN,{eid},'+','.join(str(n+i) for i in [1,2,12,11])]
   top=[n+11,n+12];ndof='UY'
  patches.append({'element':eid,'type':et,'mode':mode,'normal_onset_multiple_final':3*normal,'shear_onset_multiple_final':3*tangent,'top_nodes':top,'normal_DOF':ndof})
b+=['SHPP,WARN','CHECK','N,9991,0,0,0','N,9992,1,0,0','TYPE,3','REAL,1','EN,999,9991,9992','D,ALL,ALL,0','DDELE,9992,UX','F,9992,FX,1']
for p in patches:
 for n in p['top_nodes']:
  b += [f'D,{n},{p["normal_DOF"]},{p["normal_onset_multiple_final"]*.5e-6:.14g}',f'D,{n},UX,{p["shear_onset_multiple_final"]*1.2e-6:.14g}']
b+=['SAVE','FINISH','/SOLU','ANTYPE,STATIC','NLGEOM,OFF','NROPT,FULL','AUTOTS,OFF','NSUBST,30','TIME,1','OUTRES,ALL,ALL','SOLVE','FINISH','/POST1','SET,FIRST','*CFOPEN,cohesive_verification,csv','*DO,ii,1,30','*GET,tm,ACTIVE,0,SET,TIME','ESEL,S,ELEM,,1,10','ETABLE,ERAS','ETABLE,SN,SS,X','ETABLE,ST,SS,XY','ETABLE,DN,SD,X','ETABLE,DT,SD,XY','ETABLE,DE,SEND,DAMAGE','*DO,ee,1,10','*GET,sn,ELEM,ee,ETAB,SN','*GET,st,ELEM,ee,ETAB,ST','*GET,dn,ELEM,ee,ETAB,DN','*GET,dt,ELEM,ee,ETAB,DT','*GET,de,ELEM,ee,ETAB,DE','*VWRITE,tm,ee,dn,dt,sn,st,de','(7(E24.16,","))','*ENDDO','ALLSEL,ALL','*IF,ii,LT,30,THEN','SET,NEXT','*ENDIF','*ENDDO','*CFCLOS','FINISH','/EXIT,NOSAVE']
(dest/'model.inp').write_text('\n'.join(b)+'\n')
(dest/'case_metadata.json').write_text(json.dumps({'run_id':tag,'scope':'Uniform INTER202/204 patches verify damage initiation and SEND output semantics only; no new engineering parameter sweep','patches':patches,'law':{'normal_strength_Pa':20e6,'shear_strength_Pa':25e6,'normal_final_jump_m':25e-6,'shear_final_jump_m':60e-6,'alpha':.02,'beta':1},'small_deformation':True,'spring':'Independent COMBIN14 supplies one unconstrained DOF; does not connect to patches'},indent=2)+'\n')
print(dest)
