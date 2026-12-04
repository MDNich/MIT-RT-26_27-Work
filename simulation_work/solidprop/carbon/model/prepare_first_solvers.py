"""Generate immutable first-run thermal/pressure/CZM native decks."""
import json,math,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'configs/first_run'
cfg=json.loads((ROOT/'configs/first_run_assumptions.json').read_text())

def put(name,text,files=()):
 p=OUT/name;p.mkdir(exist_ok=False)
 (p/'model.inp').write_text(text)
 for src in files:shutil.copy2(src,p/Path(src).name)
 return p

def pressure(n):
 tag='pressure_p%d_003'%n
 cdb=ROOT/('runs/acp_build_002/passes_%d.cdb'%n)
 head=f'''/BATCH
/TITLE,ACP first-run pressure screening {n} passes
/PREP7
/INPUT,passes_{n},cdb
/PREP7
ALLSEL,ALL
KEYOPT,1,3,2
KEYOPT,1,8,2
! Rotation about cylinder Y axis removed with three tangential restraints.
NSEL,S,LOC,Y,0
D,ALL,UY,0
ALLSEL,ALL
D,1,UZ,0
D,19,UZ,0
D,10,UX,0
SFE,ALL,1,PRES,,5860543.699
NSEL,S,LOC,Y,1.2192
F,ALL,FY,{5860543.699*math.pi*.0714375**2/36:.12g}
ALLSEL,ALL
FINISH
/SOLU
ANTYPE,STATIC
NLGEOM,OFF
OUTRES,ALL,ALL
SOLVE
FINISH
/POST1
SET,LAST
RSYS,SOLU
*CFOPEN,ply_stress,csv
'''
 for k in range(1,n+1):
  head+=f'LAYER,{k}\nSHELL,MID\nETABLE,ERAS\nETABLE,S1,S,X\nETABLE,S2,S,Y\nETABLE,T12,S,XY\n*DO,ee,289,324\n*GET,a,ELEM,ee,ETAB,S1\n*GET,b,ELEM,ee,ETAB,S2\n*GET,c,ELEM,ee,ETAB,T12\n*VWRITE,{k},ee,a,b,c\n(5(E24.16,\',\'))\n*ENDDO\n'
 head+='''*CFCLOS
RSYS,0
*CFOPEN,displacement,csv
*DO,nd,1,612
*GET,xx,NODE,nd,LOC,X
*GET,yy,NODE,nd,LOC,Y
*GET,zz,NODE,nd,LOC,Z
*GET,ux,NODE,nd,U,X
*GET,uy,NODE,nd,U,Y
*GET,uz,NODE,nd,U,Z
*VWRITE,nd,xx,yy,zz,ux,uy,uz
(7(E24.16,','))
*ENDDO
*CFCLOS
NSEL,S,LOC,Y,0
*GET,nn,NODE,0,COUNT
tot=0
nd=0
*DO,jj,1,nn
nd=NDNEXT(nd)
*GET,rr,NODE,nd,RF,FY
tot=tot+rr
*ENDDO
*CFOPEN,balance,csv
*VWRITE,tot
(E24.16)
*CFCLOS
ALLSEL,ALL
FINISH
/EXIT,NOSAVE
'''
 put(tag,head,[cdb])

def thermal(tag,nl,nc,dt):
 # Unit pulse: 100 K at solid bore for 10 s; output is a thermal response function.
 ri=.0650875;rj=.0714375;ro=rj+2*.0038481; L=.001
 radii=[ri+(rj-ri)*i/nl for i in range(nl+1)]+[rj+(ro-rj)*i/nc for i in range(1,nc+1)]
 nr=len(radii);s='/BATCH\n/TITLE,Illustrative 100 K wall pulse; no cure or ablation\n/PREP7\n/UNITS,SI\nET,1,55\nKEYOPT,1,3,1\n'
 for m,k,rho,cp in [(1,.3,1400,1200),(2,.5,1562,900)]:
  s+=f'MP,KXX,{m},{k}\nMP,KYY,{m},{k}\nMP,DENS,{m},{rho}\nMP,C,{m},{cp}\n'
 for j in range(2):
  for i,x in enumerate(radii):s+=f'N,{1+i+j*nr},{x:.12g},{j*L},0\n'
 for i in range(nr-1):s+=f'MAT,{1 if i<nl else 2}\nE,{i+1},{i+2},{i+2+nr},{i+1+nr}\n'
 s+=f'''FINISH
/SOLU
ANTYPE,TRANS
TRNOPT,FULL
TIMINT,ON
IC,ALL,TEMP,25
KBC,1
D,1,TEMP,125
D,{nr+1},TEMP,125
TIME,10
DELTIM,{dt},{dt},{dt}
OUTRES,ALL,ALL
SOLVE
D,1,TEMP,25
D,{nr+1},TEMP,25
TIME,120
DELTIM,{dt},{dt},{dt}
SOLVE
FINISH
/POST1
SET,LAST
*GET,nsets,ACTIVE,0,SET,NSET
*CFOPEN,thermal_history,csv
SET,FIRST
*DO,ss,1,nsets
*GET,tm,ACTIVE,0,SET,TIME
*GET,ti,NODE,{nl+1},TEMP
*GET,to,NODE,{nr},TEMP
*GET,q1,NODE,1,RF,HEAT
*GET,q2,NODE,{nr+1},RF,HEAT
*VWRITE,tm,ti,to,q1,q2
(5(E24.16,','))
*IF,ss,LT,nsets,THEN
SET,NEXT
*ENDIF
*ENDDO
*CFCLOS
FINISH
/EXIT,NOSAVE
'''
 p=put(tag,s); (p/'mesh.json').write_text(json.dumps({'radii_m':radii,'liner_radial_elements':nl,'CF_radial_elements':nc,'dt_s':dt})+'\n')

if __name__=='__main__':
 import sys
 if sys.argv[1]=='thermal':
  thermal('thermal_001',24,24,.5);thermal('thermal_mesh_001',48,48,.5);thermal('thermal_time_001',48,48,.25)
 elif sys.argv[1]=='pressure':
  for n in [2,4,6]:pressure(n)
