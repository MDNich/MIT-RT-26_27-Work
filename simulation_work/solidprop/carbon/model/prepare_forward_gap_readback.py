"""Read native displacements on the unbonded forward land, without SOLVE."""
from pathlib import Path
from collections import Counter
import json,sys
import numpy as np
from audit_forward_results import sha
ROOT=Path(__file__).resolve().parents[1]
FACES=[(0,1,2,4,5,6),(0,1,3,4,8,7),(1,2,3,5,9,8),(2,0,3,6,7,9)]
def boundary(mesh,mat):
    faces={};counts=Counter()
    for eid,m,*ns in mesh['continuum']:
        if m!=mat:continue
        for ix in FACES:
            f=[ns[i] for i in ix];key=tuple(sorted(f[:3]));counts[key]+=1;faces[key]=f
    return [faces[k] for k,c in counts.items() if c==1]
def surface_source(src):
    p=ROOT/'runs'/src
    m=json.loads((p/'case_metadata.json').read_text());mesh=json.loads((p/'mesh.json').read_text())
    xyz={int(n):np.array(v) for n,v in mesh['nodes_m'].items()};r=.07366;t=m['bondline_mm']/1000
    al=[f for f in boundary(mesh,1) if all(abs(np.linalg.norm(xyz[n][:2])-r)<1e-9 and xyz[n][2]>(m['overlap_mm']+m['bondline_mm'])/1000-1e-9 for n in f)]
    cf=[f for f in boundary(mesh,3) if all(abs(np.linalg.norm(xyz[n][:2])-(r+t))<1e-9 and .046<xyz[n][2]<.086 for n in f)]
    alids=sorted({n for f in al for n in f});cfids=sorted({n for f in cf for n in f});ids=sorted(set(alids+cfids))
    assert len(al)>10 and len(cf)>10
    return {'source':src,'initial_bondline_mm':m['bondline_mm'],'aluminium_surface_tri6':al,'carbon_surface_tri6':cf,'aluminium_nodes':alids,'carbon_nodes':cfids,'node_coordinates_m':{n:xyz[n].tolist() for n in ids},'source_history_sha256':sha(p/'joint_history.csv'),'source_binary_sha256':{ext:sha(p/('case.'+ext)) for ext in ['db','rst']}}
if __name__=='__main__':
    tag=sys.argv[1];sources=sys.argv[2:];dest=ROOT/'configs/ring_revision_20261204'/tag;assert sources and not dest.exists()
    b=['/BATCH'];manifest=[]
    for src in sources:
        p=ROOT/'runs'/src
        assert json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'))['exit_code']==0
        source=surface_source(src);manifest.append(source);ids=list(source['node_coordinates_m'])
        prefix='\\\\Mac\\Home\\Developer\\MIT-RT-26_27-Work\\simulation_work\\solidprop\\carbon\\runs\\'+src+'\\case'
        b+=['FINISH','/CLEAR,NOSTART',f"RESUME,'{prefix}',db",'/POST1',f"FILE,'{prefix}',rst",'RSYS,0','SET,LAST','*GET,nsets,ACTIVE,0,SET,NSET',f'*DIM,gnodes,ARRAY,{len(ids)}']
        b += [f'gnodes({i+1})={n}' for i,n in enumerate(ids)]
        b += [f'*CFOPEN,{src}_gap,csv','SET,FIRST','*DO,k,1,nsets','*GET,tm,ACTIVE,0,SET,TIME','*GET,ss,ACTIVE,0,SET,SBST','*IF,ss,EQ,999999,EXIT',
              f'*DO,j,1,{len(ids)}','nd=gnodes(j)','*GET,ux,NODE,nd,U,X','*GET,uy,NODE,nd,U,Y','*GET,uz,NODE,nd,U,Z','*VWRITE,tm,nd,ux,uy,uz',"(5(E24.16,','))",'*ENDDO',
              '*IF,k,LT,nsets,THEN','SET,NEXT','*ENDIF','*ENDDO','*CFCLOS']
    b+=['FINISH','/EXIT,NOSAVE'];dest.mkdir();(dest/'model.inp').write_text('\n'.join(b)+'\n')
    (dest/'case_metadata.json').write_text(json.dumps({'run_id':tag,'evidence':'Native displacement readback only; no SOLVE command','sources':manifest},indent=2)+'\n')
    print(tag,[(s['source'],len(s['node_coordinates_m'])) for s in manifest])
