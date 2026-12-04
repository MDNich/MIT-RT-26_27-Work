"""CAD-meridian local end-joint screening, PLANE182/INTER202 axisymmetric.

This is a native MAPDL local approximation, not an ACP layered-solid export.
Preserves supplied nozzle metal; places two effective winding passes outside
the land with the specified adhesive clearance. No pressure or firing load.
"""
from pathlib import Path
import argparse,json,math,hashlib
import numpy as np
import gmsh
ROOT=Path(__file__).resolve().parents[1]

def cross2(a,b): return a[0]*b[1]-a[1]*b[0]

def effective_material():
    m=json.loads((ROOT/'configs/first_run_assumptions.json').read_text())['material_SI']
    S=np.zeros((6,6));E=[m['E1'],m['E2'],m['E3']]
    for i in range(3):S[i,i]=1/E[i]
    for i,j,key in [(0,1,'nu12'),(0,2,'nu13'),(1,2,'nu23')]:S[i,j]=S[j,i]=-m[key]/E[i]
    S[3,3]=1/m['G23'];S[4,4]=1/m['G31'];S[5,5]=1/m['G12']
    C=np.linalg.inv(S);pairs=[(0,0),(1,1),(2,2),(1,2),(0,2),(0,1)]
    T=np.zeros((3,3,3,3))
    for a,(i,j) in enumerate(pairs):
        for b,(k,l) in enumerate(pairs):
            for u,v in [(i,j),(j,i)]:
                for w,x in [(k,l),(l,k)]:T[u,v,w,x]=C[a,b]
    avg=np.zeros_like(T)
    for angle in [54.73,-54.73]:
        c=math.cos(math.radians(angle));s=math.sin(math.radians(angle))
        R=np.array([[0,0,1],[c,-s,0],[s,c,0]])
        avg+=np.einsum('ia,jb,kc,ld,abcd->ijkl',R,R,R,R,T)/2
    Cg=np.array([[avg[i,j,k,l] for k,l in pairs] for i,j in pairs]);Sg=np.linalg.inv(Cg)
    assert np.min(np.linalg.eigvalsh(Cg))>0
    props=dict(EX=1/Sg[0,0],EY=1/Sg[1,1],EZ=1/Sg[2,2],
               PRXY=-Sg[1,0]/Sg[0,0],PRXZ=-Sg[2,0]/Sg[0,0],PRYZ=-Sg[2,1]/Sg[1,1],
               GXY=1/Sg[5,5],GXZ=1/Sg[4,4],GYZ=1/Sg[3,3])
    return props,{'coordinate_order':['radial','axial','hoop'],'stiffness_Pa':Cg.tolist(),
                  'method':'Equal +/-54.73 deg rotated 3D lamina stiffness average; no extension-twist coupling',
                  'source':'configs/first_run_assumptions.json','properties_SI':props}

def nozzle_polygon():
    data=json.loads((ROOT/'validation/ring_cad_audit_20261204.json').read_text())[0]
    edges=[(np.array(e[0][:2]),np.array(e[-1][:2])) for e in data['section_xy_mm'] if min(p[1] for p in e)>0]
    loop=[edges.pop(0)[0]]
    # Rebuild including the first edge, then chain all native straight segments.
    edges=[(np.array(e[0][:2]),np.array(e[-1][:2])) for e in data['section_xy_mm'] if min(p[1] for p in e)>0]
    for _ in range(len(edges)):
        for i,(a,b) in enumerate(edges):
            if np.linalg.norm(a-loop[-1])<1e-5:loop.append(b);edges.pop(i);break
            if np.linalg.norm(b-loop[-1])<1e-5:loop.append(a);edges.pop(i);break
        else:raise ValueError('Disconnected CAD section')
    assert np.linalg.norm(loop[0]-loop[-1])<1e-5
    # Solver X = radius, Y = distance inward from the native shoulder plane.
    return np.array([[p[1],73.5076-p[0]] for p in loop[:-1]]),data

def create_mesh(thickness_mm,size_mm):
    ring,cad=nozzle_polygon();t=thickness_mm;R=71.4375;lip=78.359;ri=R+t;ply=3.8481;ov=50.00625;L=100.0125
    # Actual native groove: 4.318 mm deep, 7.1374 mm wide; adhesive fills it.
    g1=73.5076-32.0548;g2=73.5076-24.9174;gr=67.1195
    epoxy=np.array([(R,0),(lip,0),(lip,t),(ri,t),(ri,ov+t),(R,ov+t),(R,g2),(gr,g2),(gr,g1),(R,g1)])
    cf1=np.array([(ri,t),(ri+ply,t),(ri+ply,L),(ri,L)])
    cf2=np.array([(ri+ply,t),(ri+2*ply,t),(ri+2*ply,L),(ri+ply,L)])
    polys=[ring,epoxy,cf1,cf2]
    gmsh.initialize();gmsh.option.setNumber('General.Terminal',0)
    try:
        occ=gmsh.model.occ;surfs=[]
        for poly in polys:
            pts=[occ.addPoint(float(p[0]),float(p[1]),0) for p in poly]
            lines=[occ.addLine(pts[i],pts[(i+1)%len(pts)]) for i in range(len(pts))]
            surfs.append(occ.addPlaneSurface([occ.addCurveLoop(lines)]))
        _,mapping=occ.fragment([(2,surfs[0])],[(2,x) for x in surfs[1:]])
        occ.synchronize();regions={}
        for mat,ents in enumerate(mapping,1):
            for dim,tag in ents:
                if dim==2:assert tag not in regions;regions[tag]=mat
        assert len(regions)>=4
        edge_mats={}
        for surf,mat in regions.items():
            for dim,e in gmsh.model.getBoundary([(2,surf)],oriented=False):edge_mats.setdefault(e,set()).add(mat)
        fine_edges=[e for e,mats in edge_mats.items() if 2 in mats and bool(mats & {3,4})]
        field=gmsh.model.mesh.field
        field.add('Distance',1);field.setNumbers(1,'CurvesList',fine_edges);field.setNumber(1,'Sampling',600)
        field.add('Threshold',2)
        bond_h=min(t/2,.25)*size_mm
        for key,v in {'InField':1,'SizeMin':bond_h,'SizeMax':size_mm,'DistMin':t,'DistMax':2.0}.items():field.setNumber(2,key,v)
        field.setAsBackgroundMesh(2)
        gmsh.option.setNumber('Mesh.MeshSizeFromPoints',0);gmsh.option.setNumber('Mesh.MeshSizeFromCurvature',0)
        gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary',0)
        gmsh.option.setNumber('Mesh.Algorithm',6)
        gmsh.option.setNumber('Mesh.RecombineAll',1);gmsh.option.setNumber('Mesh.RecombinationAlgorithm',1)
        gmsh.model.mesh.generate(2)
        tags,xyz,_=gmsh.model.mesh.getNodes();coords={int(n):np.array(p[:2]) for n,p in zip(tags,xyz.reshape(-1,3))}
        triangles=[];edge_tri={}
        for surf,mat in regions.items():
            types,etags,conn=gmsh.model.mesh.getElements(2,surf)
            for typ,ids,con in zip(types,etags,conn):
                assert typ in [2,3]
                for e,ns in zip(ids,con.reshape(-1,3 if typ==2 else 4)):
                    ns=list(map(int,ns));p=np.array([coords[n] for n in ns]);cross=cross2(p[1]-p[0],p[2]-p[0])
                    if cross<0:ns=ns[::-1]
                    cells=[ns]
                    if len(ns)==4:
                        p=np.array([coords[n] for n in ns]);angles=[]
                        for i in range(4):
                            u=p[(i-1)%4]-p[i];v=p[(i+1)%4]-p[i]
                            angles.append(math.degrees(math.acos(np.clip(np.dot(u,v)/np.linalg.norm(u)/np.linalg.norm(v),-1,1))))
                        directions=np.roll(p,-1,axis=0)-p
                        parallel=[math.degrees(math.acos(np.clip(abs(np.dot(directions[i],directions[i+2]))/np.linalg.norm(directions[i])/np.linalg.norm(directions[i+2]),0,1))) for i in [0,1]]
                        if max(angles)>150 or max(parallel)>65:
                            # Replace a rare poorly shaped recombined quad; retain its boundary nodes.
                            cells=[[ns[0],ns[1],ns[2]],[ns[0],ns[2],ns[3]]]
                    for cell in cells:
                        triangles.append((int(e),mat,cell))
                        for a,b in zip(cell,cell[1:]+cell[:1]):edge_tri[(mat,tuple(sorted([a,b])))]=np.mean([coords[n] for n in cell],axis=0)
        shared=[]
        for edge,mats in edge_mats.items():
            if len(mats)!=2:continue
            types,_,conn=gmsh.model.mesh.getElements(1,edge)
            for typ,con in zip(types,conn):
                assert typ==1
                for ns in con.reshape(-1,2):shared.append((sorted(mats),list(map(int,ns))))
        volumes={i:0. for i in range(1,5)}
        for _,mat,ns in triangles:
            p=np.array([coords[n] for n in ns]);q=np.roll(p,-1,axis=0)
            cr=p[:,0]*q[:,1]-q[:,0]*p[:,1]
            volumes[mat]+=2*math.pi*np.sum((p[:,0]+q[:,0])*cr)/6
        assert abs(volumes[1]/cad['volume_mm3']-1)<1e-7
        meta={'native_CAD':cad['source'],'native_CAD_sha256':cad['sha256'],'aluminium_volume_mesh_mm3':volumes[1],
              'aluminium_volume_CAD_mm3':cad['volume_mm3'],'domain_volumes_mm3':volumes,'mesh_size_far_mm':size_mm,
              'mesh_size_bond_mm':bond_h,'continuum_elements':len(triangles),
              'continuum_triangles':sum(len(ns)==3 for _,_,ns in triangles),'nodes_before_split':len(coords),
              'bondline_mm':t,'overlap_mm':ov,'CF_inner_radius_mm':ri,'CF_outer_radius_mm':ri+2*ply,
              'lip_radius_mm':lip,'CF_pass_count':2,'passes_effectively_balanced':True,
              'polygon_r_z_mm':{str(i+1):p.tolist() for i,p in enumerate(polys)},
              'assumptions':['Metal geometry preserved; CFRP local ID enlarged by twice bondline thickness',
              'Selected thickness applies to cylindrical land and cut-end lip; native groove is epoxy-filled',
              'Bonded axial length 50.00625 mm; remaining inserted land unbonded and contact omitted',
              'Local axial pull only; no hoop pressure, phenolic support, nozzle seating contact or thermal coupling',
              'Full rotational geometry; balanced effective CFRP cannot recover individual tow stresses']}
        return coords,triangles,shared,edge_tri,meta
    finally:gmsh.finalize()

def prepare(tag,mode,thickness,size,umax,step):
    dest=ROOT/'configs/ring_revision_20261204'/tag
    assert not dest.exists(),dest
    coords,tris,shared,edge_tri,meta=create_mesh(thickness,size)
    parent={}
    for _,mat,ns in tris:
        for n in ns:parent[(mat,n)]=(mat,n)
    def find(k):
        while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
        return k
    def union(a,b):parent[find(b)]=find(a)
    def active(mats):
        return (mode=='epoxy_aluminium' and mats==[1,2]) or (mode=='cf_epoxy' and mats in [[2,3],[2,4]]) or (mode=='ply_ply' and mats==[3,4])
    for mats,ns in shared:
        if not active(mats):
            for n in ns:union((mats[0],n),(mats[1],n))
    roots=sorted({find(k) for k in parent});number={k:i+1 for i,k in enumerate(roots)}
    node=lambda mat,n:number[find((mat,n))]
    props,material=effective_material();meta['effective_CFRP_material']=material
    b=['/BATCH','/TITLE,Native nozzle CAD local bonded lip axial pull','/PREP7','/UNITS,SI',
       'ET,1,182','KEYOPT,1,1,0','KEYOPT,1,3,1','ET,2,202','KEYOPT,2,3,1',
       'MP,EX,1,69e9','MP,PRXY,1,.33','MP,EX,2,2564849712.996','MP,PRXY,2,.35']
    b += [f'MP,{key},3,{v:.14g}' for key,v in props.items()]
    b += ['TB,CZM,10,1,,BILI','TBDATA,1,20e6,0.000025,25e6,0.000060,.02,1']
    nodes={}
    for (mat,n),nid in number.items():
        xy=coords[n]/1000;nodes[nid]=xy.tolist();b.append(f'N,{nid},{xy[0]:.14g},{xy[1]:.14g},0')
    b.append('TYPE,1');eid=0;elements=[]
    for _,mat,ns in tris:
        en=[node(mat,n) for n in ns];eid+=1;b += [f'MAT,{min(mat,3)}','E,'+','.join(map(str,en+[en[-1]] if len(en)==3 else en))];elements.append([eid,mat,*en])
    cohesive=[];b+=['TYPE,2','MAT,10']
    for mats,ns in shared:
        if not active(mats):continue
        lo,hi=mats;a,c=ns;xy0=coords[a];xy1=coords[c]
        cen=edge_tri[(lo,tuple(sorted(ns)))];tangent=xy1-xy0
        if cross2(tangent,cen-(xy0+xy1)/2)>0:a,c=c,a
        en=[node(lo,a),node(lo,c),node(hi,c),node(hi,a)]
        if en[0]==en[3] and en[1]==en[2]:continue
        eid+=1;b.append('E,'+','.join(map(str,en)));cohesive.append({'element':eid,'nodes':en,'materials':mats,
              'midpoint_mm':((coords[a]+coords[c])/2).tolist(),'length_mm':float(np.linalg.norm(coords[a]-coords[c]))})
    fixed=sorted({node(mat,n) for _,mat,ns in tris if mat in [3,4] for n in ns if abs(coords[n][1]-100.0125)<1e-5})
    ymin=min(p[1] for p in coords.values());loaded=sorted({node(mat,n) for _,mat,ns in tris if mat==1 for n in ns if abs(coords[n][1]-ymin)<1e-5})
    assert len(fixed)>2 and len(loaded)>2 and cohesive
    for name,ids,dof,value in [('FIXED',fixed,'UY',0),('LOADED',loaded,'UY',-umax/1000)]:
        b+=['NSEL,NONE']+[f'NSEL,A,NODE,,{n}' for n in ids]+[f'CM,{name},NODE',f'D,ALL,{dof},{value:.12g}','ALLSEL,ALL']
    b+=['ESEL,NONE']+[f'ESEL,A,ELEM,,{e["element"]}' for e in cohesive]+['CM,COHESIVE,ELEM','ALLSEL,ALL',
        'SAVE','FINISH','/SOLU','ANTYPE,STATIC','NLGEOM,ON','NROPT,FULL','LNSRCH,ON','NEQIT,40','AUTOTS,ON',
        f'DELTIM,{step},{step/100},{step}','TIME,1','OUTRES,ALL,ALL','SOLVE','FINISH']
    b+=post_commands()
    meta.update(run_id=tag,mode=mode,maximum_pull_mm=umax,maximum_time_increment=step,
                native_nodes=len(nodes),cohesive_elements=len(cohesive),fixed_nodes=fixed,loaded_nodes=loaded,
                pressure_equivalence='Full 360 degree axial reaction divided by pi*(0.0714375 m)^2; no radial pressure applied',
                cohesive_law='Same uncalibrated 20/25 MPa, 250/750 J/m2 BILI surrogate as first run')
    dest.mkdir();(dest/'model.inp').write_text('\n'.join(b)+'\n')
    (dest/'case_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    (dest/'mesh.json').write_text(json.dumps({'nodes_m':nodes,'continuum':elements,'cohesive':cohesive},separators=(',',':'))+'\n')
    print(json.dumps({k:meta[k] for k in ['run_id','native_nodes','continuum_triangles','cohesive_elements','bondline_mm']},indent=2))

def post_commands():
    return ['/POST1','SET,LAST','*GET,nsets,ACTIVE,0,SET,NSET','*CFOPEN,joint_history,csv','SET,FIRST','*DO,ii,1,nsets',
    '*GET,tm,ACTIVE,0,SET,TIME','*GET,ss,ACTIVE,0,SET,SBST','*IF,ss,EQ,999999,THEN','SET,PREVIOUS','*EXIT','*ENDIF',
    'CMSEL,S,LOADED','*GET,nn,NODE,0,COUNT','fr=0','nd=0','*DO,j,1,nn','nd=NDNEXT(nd)','*GET,rf,NODE,nd,RF,FY','fr=fr+rf','*ENDDO',
    'CMSEL,S,FIXED','*GET,nn,NODE,0,COUNT','fr0=0','nd=0','*DO,j,1,nn','nd=NDNEXT(nd)','*GET,rf,NODE,nd,RF,FY','fr0=fr0+rf','*ENDDO',
    'ALLSEL,ALL','CMSEL,S,COHESIVE','ETABLE,ERAS','ETABLE,TN,SS,X','ETABLE,TT,SS,XY','ETABLE,DMGEN,SEND,DAMAGE',
    'dmgmax=0','tnmax=0','ttmax=0','*GET,nn,ELEM,0,COUNT','ee=0','*DO,j,1,nn','ee=ELNEXT(ee)',
    '*GET,dd,ELEM,ee,ETAB,DMGEN','*GET,tn,ELEM,ee,ETAB,TN','*GET,tt,ELEM,ee,ETAB,TT',
    'dmgmax=MAX(dmgmax,dd)','tnmax=MAX(tnmax,tn)','ttmax=MAX(ttmax,ABS(tt))','*ENDDO',
    '*VWRITE,tm,fr,fr0,dmgmax,tnmax,ttmax',"(6(E24.16,','))",'ALLSEL,ALL','*IF,ii,LT,nsets,THEN','SET,NEXT','*ENDIF','*ENDDO','*CFCLOS',
    'ALLSEL,ALL','*CFOPEN,node_last,csv','nd=0','*GET,nn,NODE,0,COUNT','*DO,j,1,nn','nd=NDNEXT(nd)',
    '*GET,ux,NODE,nd,U,X','*GET,uy,NODE,nd,U,Y','*VWRITE,nd,ux,uy',"(3(E24.16,','))",'*ENDDO','*CFCLOS',
    'CMSEL,S,COHESIVE','ETABLE,REFL','*CFOPEN,interface_last,csv','ee=0','*GET,nn,ELEM,0,COUNT','*DO,j,1,nn','ee=ELNEXT(ee)',
    '*GET,tn,ELEM,ee,ETAB,TN','*GET,tt,ELEM,ee,ETAB,TT','*GET,de,ELEM,ee,ETAB,DMGEN','*VWRITE,ee,tn,tt,de',"(4(E24.16,','))",'*ENDDO','*CFCLOS',
    'ALLSEL,ALL','FINISH','/EXIT,NOSAVE']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('tag');p.add_argument('mode',choices=['epoxy_aluminium','cf_epoxy','ply_ply'])
    p.add_argument('--thou',type=float,required=True);p.add_argument('--mesh',type=float,default=1.0)
    p.add_argument('--pull-mm',type=float,default=.6);p.add_argument('--step',type=float,default=.01)
    a=p.parse_args();prepare(a.tag,a.mode,a.thou*.0254,a.mesh,a.pull_mm,a.step)
