"""Prepare a read-only native displacement audit of omitted unbonded-land contact.

Uses existing, finished RST/DB pairs; performs no new structural solve.
"""
from pathlib import Path
from collections import Counter
import json,sys,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()
tag=sys.argv[1];sources=sys.argv[2:];dest=ROOT/'configs/ring_revision_20261204'/tag
assert sources and not dest.exists()
b=['/BATCH'];manifest=[]
for src in sources:
    p=ROOT/'runs'/src;receipt=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert receipt['exit_code']==0
    m=json.loads((p/'case_metadata.json').read_text());mesh=json.loads((p/'mesh.json').read_text())
    xy={int(n):np.array(v) for n,v in mesh['nodes_m'].items()}
    edges=Counter()
    for _,mat,*ns in mesh['continuum']:
        if mat==1:
            for a,c in zip(ns,ns[1:]+ns[:1]):edges[tuple(sorted([a,c]))]+=1
    al_edges=[list(e) for e,count in edges.items() if count==1 and all(xy[n][0]>.066 for n in e) and all(xy[n][1]>.04 for n in e)]
    carbon_ids={n for _,mat,*ns in mesh['continuum'] if mat in [3,4] for n in ns}
    cf_nodes=sorted(n for n,v in xy.items() if n in carbon_ids and abs(v[0]-m['CF_inner_radius_mm']/1000)<1e-8 and
                     (m['overlap_mm']+m['bondline_mm'])/1000-1e-8<=v[1]<=.062)
    ids=sorted(set(cf_nodes)|{n for e in al_edges for n in e});assert len(cf_nodes)>5 and len(al_edges)>5
    prefix='\\\\Mac\\Home\\Developer\\MIT-RT-26_27-Work\\simulation_work\\solidprop\\carbon\\runs\\'+src+'\\case'
    b+=['FINISH','/CLEAR,NOSTART',f"RESUME,'{prefix}',db",'/POST1',f"FILE,'{prefix}',rst",'SET,LAST','*GET,nsets,ACTIVE,0,SET,NSET',f'*DIM,gnodes,ARRAY,{len(ids)}']
    b += [f'gnodes({i+1})={n}' for i,n in enumerate(ids)]
    b += [f'*CFOPEN,{src}_gap,csv','SET,FIRST','*DO,k,1,nsets','*GET,tm,ACTIVE,0,SET,TIME','*GET,ss,ACTIVE,0,SET,SBST','*IF,ss,EQ,999999,EXIT',
          f'*DO,j,1,{len(ids)}','nd=gnodes(j)','*GET,ux,NODE,nd,U,X','*GET,uy,NODE,nd,U,Y','*VWRITE,tm,nd,ux,uy',"(4(E24.16,','))",'*ENDDO',
          '*IF,k,LT,nsets,THEN','SET,NEXT','*ENDIF','*ENDDO','*CFCLOS']
    manifest.append({'source':src,'initial_bondline_mm':m['bondline_mm'],'source_binary_sha256':{ext:sha(p/('case.'+ext)) for ext in ['db','rst']},
        'aluminium_boundary_edges':al_edges,'carbon_boundary_nodes':cf_nodes,'node_coordinates_m':{str(n):xy[n].tolist() for n in ids},
        'source_history_sha256':sha(p/'joint_history.csv')})
b+=['FINISH','/EXIT,NOSAVE'];dest.mkdir();(dest/'model.inp').write_text('\n'.join(b)+'\n')
(dest/'case_metadata.json').write_text(json.dumps({'run_id':tag,'evidence':'Native displacement readback only; no SOLVE command','sources':manifest},indent=2)+'\n')
print(tag,len(sources),'readbacks')
