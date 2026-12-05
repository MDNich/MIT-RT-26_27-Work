"""Native forward-ring CAD, 1/16 mirror sector, quadratic solid/cohesive mesh.

Preserves the supplied metal and holes. Enlarges local winding per user decision.
This local effective-laminate model is separate from the existing native ACP tube.
"""
from pathlib import Path
from itertools import combinations
import argparse, json, math, hashlib
import numpy as np
import gmsh
from prepare_ring_joint import effective_material

ROOT=Path(__file__).resolve().parents[1]
CAD=ROOT/'inputs/geometry/end_rings_20261204/iris-prop-frr-v1.STEP'
ANGLE=math.pi/8
R=73.66; LIP=78.486; SHOULDER=-1.430485562397129
OVERLAP=50.00625; LENGTH=100.0125; PLY=3.8481

def mesh(t,size):
    gmsh.initialize();gmsh.option.setNumber('General.Terminal',0)
    try:
        occ=gmsh.model.occ
        metal=occ.importShapes(str(CAD),highestDimOnly=True)
        assert len(metal)==1 and metal[0][0]==3
        original=occ.getMass(*metal[0])
        expected=json.loads((ROOT/'validation/ring_cad_audit_20261204.json').read_text())[1]
        assert abs(original/expected['volume_mm3']-1)<2e-8
        # native (x,y,z) -> (z,y,shoulder-x), a proper rotation and translation.
        occ.rotate(metal,0,0,0,0,1,0,math.pi/2);occ.translate(metal,0,0,SHOULDER)
        wedge=occ.addCylinder(0,0,-60,0,0,170,100,angle=ANGLE)
        metal,_=occ.intersect(metal,[(3,wedge)])
        assert len(metal)==1
        sector=occ.getMass(*metal[0]);assert abs(sector*16/original-1)<3e-6
        def annulus(ri,ro,z0,z1):
            outer=occ.addCylinder(0,0,z0,0,0,z1-z0,ro,angle=ANGLE)
            inner=occ.addCylinder(0,0,z0,0,0,z1-z0,ri,angle=ANGLE)
            v,_=occ.cut([(3,outer)],[(3,inner)]);assert len(v)==1
            return v[0]
        side=annulus(R,R+t,0,OVERLAP+t)
        lip=annulus(R,LIP,0,t)
        ep,_=occ.fuse([side],[lip]);assert len(ep)==1
        cf1=annulus(R+t,R+t+PLY,t,LENGTH)
        cf2=annulus(R+t+PLY,R+t+2*PLY,t,LENGTH)
        _,mapping=occ.fragment(metal,ep+[cf1,cf2]);occ.synchronize()
        regions={}
        for mat,ents in enumerate(mapping,1):
            for dim,tag in ents:
                if dim==3:assert tag not in regions;regions[tag]=mat
        assert set(regions.values())=={1,2,3,4}
        volumes={i:sum(occ.getMass(3,k) for k,v in regions.items() if v==i) for i in range(1,5)}
        assert abs(volumes[1]/sector-1)<1e-7
        face_mats={}
        for vol,mat in regions.items():
            for dim,face in gmsh.model.getBoundary([(3,vol)],oriented=False):face_mats.setdefault(face,set()).add(mat)
        fine=[f for f,m in face_mats.items() if 2 in m]
        field=gmsh.model.mesh.field
        field.add('Distance',1);field.setNumbers(1,'SurfacesList',fine);field.setNumber(1,'Sampling',150)
        field.add('Threshold',2)
        for k,v in {'InField':1,'SizeMin':size*.6,'SizeMax':size,'DistMin':1,'DistMax':5}.items():field.setNumber(2,k,v)
        field.setAsBackgroundMesh(2)
        for k,v in {'Mesh.MeshSizeFromPoints':0,'Mesh.MeshSizeFromCurvature':0,'Mesh.MeshSizeExtendFromBoundary':0,
                    'Mesh.Algorithm':6,'Mesh.Algorithm3D':1,'Mesh.Optimize':1,'Mesh.ElementOrder':2}.items():gmsh.option.setNumber(k,v)
        gmsh.model.mesh.generate(3)
        # Gmsh's reference coordinates define the exact mid-edge permutation.
        local=np.array(gmsh.model.mesh.getElementProperties(11)[4]).reshape(-1,3)
        pairs=[(0,1),(1,2),(2,0),(0,3),(1,3),(2,3)]
        reorder=list(range(4))+[int(np.argmin(np.linalg.norm(local-(local[a]+local[b])/2,axis=1))) for a,b in pairs]
        assert len(set(reorder))==10
        tags,xyz,_=gmsh.model.mesh.getNodes();coords={int(n):p for n,p in zip(tags,xyz.reshape(-1,3))}
        cells=[];face_centroid={};all_eids=[]
        for vol,mat in regions.items():
            types,eids,conn=gmsh.model.mesh.getElements(3,vol)
            for typ,ids,ns in zip(types,eids,conn):
                assert typ==11
                for eid,c in zip(ids,ns.reshape(-1,10)):
                    nodes=[int(c[i]) for i in reorder];cells.append([mat,nodes]);all_eids.append(int(eid))
                    center=np.mean([coords[n] for n in nodes[:4]],axis=0)
                    for face in combinations(nodes[:4],3):face_centroid[(mat,tuple(sorted(face)))]=center
        quality=np.array(gmsh.model.mesh.getElementQualities(all_eids,'minSJ'))
        assert np.min(quality)>0,('Inverted quadratic element',float(np.min(quality)))
        interfaces=[];areas={}
        for f,mats in face_mats.items():
            if len(mats)!=2:continue
            ms=sorted(mats);areas[str(ms)]=areas.get(str(ms),0)+occ.getMass(2,f)
            types,_,conn=gmsh.model.mesh.getElements(2,f)
            for typ,ns in zip(types,conn):
                assert typ==9
                for nodes in ns.reshape(-1,6):
                    a,b,c,ab,bc,ca=map(int,nodes)
                    mid={frozenset([a,b]):ab,frozenset([b,c]):bc,frozenset([c,a]):ca}
                    cen=face_centroid[(ms[0],tuple(sorted([a,b,c])))];pts=np.array([coords[n] for n in [a,b,c]])
                    if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),cen-np.mean(pts,axis=0))>0:b,c=c,b
                    interfaces.append([ms,[a,b,c,mid[frozenset([a,b])],mid[frozenset([b,c])],mid[frozenset([c,a])]]])
        meta={'native_CAD':str(CAD.relative_to(ROOT)),'native_CAD_sha256':hashlib.sha256(CAD.read_bytes()).hexdigest(),
            'native_aluminium_full_volume_mm3':original,'aluminium_sector_CAD_volume_mm3':sector,'sector_multiplier':16,
            'sector_angle_deg':22.5,'native_to_model':'X=native Z; Y=native Y; Z=shoulder-native X','shoulder_native_X_mm':SHOULDER,
            'domain_CAD_volumes_mm3':volumes,'shared_CAD_areas_sector_mm2':areas,'mesh_size_far_mm':size,'mesh_size_interface_mm':size*.6,
            'minimum_scaled_Jacobian':float(np.min(quality)),'continuum_elements':len(cells),'nodes_before_split':len(coords),
            'bondline_mm':t,'local_CF_ID_mm':2*(R+t),'CF_outer_radius_mm':R+t+2*PLY,'overlap_mm':OVERLAP,
            'CF_pass_count':2,'assumptions':['Actual native metal and eight radial holes retained by a verified 1/16 mirror sector',
            'User-approved larger winding ID; two effective balanced carbon passes remain enlarged over local 100 mm domain',
            'Epoxy bridges open radial holes; no bolts or epoxy plugs inferred',
            'Selected gap applies to cylinder and lip; only 50 mm cylindrical overlap bonded',
            'Contact beyond bond, remote diameter transition, liner support, radial pressure and thermal coupling omitted']}
        return coords,cells,interfaces,meta
    finally:gmsh.finalize()

def prepare(tag,mode,t,size,pull,step,cache=None):
    dest=ROOT/'configs/ring_revision_20261204'/tag;assert not dest.exists(),dest
    if cache and cache.exists():
        data=json.loads(cache.read_text());coords={int(n):np.array(p) for n,p in data['coords'].items()};cells=data['cells'];interfaces=data['interfaces'];meta=data['meta']
        assert meta['bondline_mm']==t and meta['mesh_size_far_mm']==size
    else:
        coords,cells,interfaces,meta=mesh(t,size)
        if cache:
            cache.parent.mkdir(exist_ok=True,parents=True);cache.write_text(json.dumps({'coords':{n:p.tolist() for n,p in coords.items()},'cells':cells,'interfaces':interfaces,'meta':meta}))
    parent={(mat,n):(mat,n) for mat,ns in cells for n in ns}
    def find(k):
        while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
        return k
    def active(ms):return (mode=='epoxy_aluminium' and ms==[1,2]) or (mode=='cf_epoxy' and ms in [[2,3],[2,4]]) or (mode=='ply_ply' and ms==[3,4])
    for ms,ns in interfaces:
        if not active(ms):
            for n in ns:parent[find((ms[1],n))]=find((ms[0],n))
    roots=sorted({find(k) for k in parent});number={k:i+1 for i,k in enumerate(roots)};node=lambda mat,n:number[find((mat,n))]
    nodes={nid:(coords[n]/1000).tolist() for (mat,n),nid in number.items()}
    _,material=effective_material();C=np.array(material['stiffness_Pa']);S=np.linalg.inv(C);ix=[0,2,1,3,5,4];S=S[np.ix_(ix,ix)]
    # Original basis radial/axial/hoop -> cylindrical radial/hoop/axial.
    props={k:v for k,v in zip(['EX','EY','EZ'],1/np.diag(S)[:3])}
    props.update(PRXY=-S[1,0]/S[0,0],PRXZ=-S[2,0]/S[0,0],PRYZ=-S[2,1]/S[1,1],GXY=1/S[5,5],GXZ=1/S[4,4],GYZ=1/S[3,3])
    b=['/BATCH','/TITLE,Native forward ring sector enlarged winding bonded lip','/NOPR','/PREP7','/UNITS,SI',
       'ET,1,187','ET,2,204','MP,EX,1,69e9','MP,PRXY,1,.33','MP,EX,2,2564849712.996','MP,PRXY,2,.35']
    b += [f'MP,{k},3,{v:.14g}' for k,v in props.items()]
    b += ['TB,CZM,10,1,,BILI','TBDATA,1,20e6,0.000025,25e6,0.000060,.02,1','LOCAL,11,1,0,0,0','CSYS,0']
    b += [f'N,{n},'+','.join(f'{v:.14g}' for v in xyz) for n,xyz in nodes.items()]
    b+=['TYPE,1'];elements=[];eid=0
    for mat,ns in cells:
        ids=[node(mat,n) for n in ns];eid+=1;elements.append([eid,mat,*ids])
        b += [f'MAT,{min(mat,3)}',f'ESYS,{11 if mat in [3,4] else 0}','E,'+','.join(map(str,ids[:8])),'EMORE,'+','.join(map(str,ids[8:]))]
    # E accepts only eight nodes: defer shape checks until EMORE supplies all
    # quadratic interface midsides. The documented collapsed edges trigger the
    # generic checker; independently verify them and strictly check SOLID187.
    b+=['SHPP,OFF','TYPE,2','MAT,10','ESYS,0'];cohesive=[]
    for ms,ns in interfaces:
        if not active(ms):continue
        a,c,d,ac,cd,da=ns;lo,hi=ms
        bottom=[node(lo,n) for n in [a,c,d,d,ac,cd,d,da]];top=[node(hi,n) for n in [a,c,d,d,ac,cd,d,da]]
        ids=bottom[:4]+top[:4]+bottom[4:]+top[4:];eid+=1
        b+=['E,'+','.join(map(str,ids[:8])),'EMORE,'+','.join(map(str,ids[8:]))]
        cohesive.append({'element':eid,'nodes':ids,'materials':ms})
    fixed=sorted({node(mat,n) for mat,ns in cells if mat in [3,4] for n in ns if abs(coords[n][2]-LENGTH)<1e-5})
    zmin=min(coords[n][2] for mat,ns in cells if mat==1 for n in ns)
    loaded=sorted({node(mat,n) for mat,ns in cells if mat==1 for n in ns if abs(coords[n][2]-zmin)<1e-5})
    sym=sorted(n for n,p in nodes.items() if abs(p[1])<1e-9 or abs(p[1]*math.cos(ANGLE)-p[0]*math.sin(ANGLE))<1e-9)
    assert len(fixed)>10 and len(loaded)>10 and cohesive
    b+=['SHPP,ON','CSYS,1','NROTAT,ALL','CSYS,0']
    for name,ids,dof,v in [('SYMM',sym,'UY',0),('FIXED',fixed,'UZ',0),('LOADED',loaded,'UZ',-pull/1000)]:
        b+=['NSEL,NONE']+[f'NSEL,A,NODE,,{n}' for n in ids]+[f'CM,{name},NODE',f'D,ALL,{dof},{v:.14g}','ALLSEL,ALL']
    b+=['ESEL,NONE']+[f'ESEL,A,ELEM,,{c["element"]}' for c in cohesive]+['CM,COHESIVE,ELEM','ALLSEL,ALL','/GOPR',
        'ESEL,S,TYPE,,1','CHECK,ESEL,ERR','*GET,nbad,ELEM,0,COUNT',
        '*CFOPEN,continuum_shape_check,csv','*VWRITE,nbad','(F12.0)','*CFCLOS',
        '*IF,nbad,GT,0,THEN','/EXIT,NOSAVE','*ENDIF','ALLSEL,ALL',
        'SHPP,WARN','CHECK','SAVE','FINISH','/SOLU',
        'ANTYPE,STATIC','NLGEOM,ON','NROPT,FULL','LNSRCH,ON','NEQIT,35','AUTOTS,ON',f'DELTIM,{step},{step/100},{step}',
        'TIME,1','OUTRES,ALL,NONE','OUTRES,NSOL,ALL','OUTRES,RSOL,ALL','OUTRES,ESOL,ALL,COHESIVE','SOLVE','FINISH']
    b+=post_commands()
    meta.update(run_id=tag,mode=mode,maximum_pull_mm=pull,maximum_time_increment=step,native_nodes=len(nodes),cohesive_elements=len(cohesive),
       shape_check_policy='Strict CHECK/ESEL/ERR on all SOLID187; documented INTER204 K=L=S,O=P=W collapsed edges use SHPP,WARN, supported by exact native patch 002 and independent force integration; no physical midsides omitted',
       fixed_nodes=fixed,loaded_nodes=loaded,symmetry_nodes=sym,effective_CFRP_material=material,cylindrical_CFRP_properties_SI=props,
       pressure_equivalence='16 times sector axial reaction / pi*(0.0714375 m)^2; original seal diameter retained; no radial pressure',
       references=['https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ans_elem/Hlp_E_SOLID187.html',
                   'https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ans_elem/Hlp_E_INTER204.html'])
    dest.mkdir();(dest/'model.inp').write_text('\n'.join(b)+'\n');(dest/'case_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    (dest/'mesh.json').write_text(json.dumps({'nodes_m':nodes,'continuum':elements,'cohesive':cohesive},separators=(',',':'))+'\n')
    print(json.dumps({k:meta[k] for k in ['run_id','native_nodes','continuum_elements','cohesive_elements','minimum_scaled_Jacobian','local_CF_ID_mm']},indent=2),flush=True)

def post_commands():
    return ['/POST1','RSYS,0','SET,LAST','*GET,nsets,ACTIVE,0,SET,NSET','*CFOPEN,joint_history,csv','SET,FIRST','*DO,ii,1,nsets',
        '*GET,tm,ACTIVE,0,SET,TIME','*GET,ss,ACTIVE,0,SET,SBST','*IF,ss,EQ,999999,THEN','SET,PREVIOUS','*EXIT','*ENDIF',
        'CMSEL,S,LOADED','*GET,nn,NODE,0,COUNT','fr=0','nd=0','*DO,j,1,nn','nd=NDNEXT(nd)','*GET,rf,NODE,nd,RF,FZ','fr=fr+rf','*ENDDO',
        'CMSEL,S,FIXED','*GET,nn,NODE,0,COUNT','fr0=0','nd=0','*DO,j,1,nn','nd=NDNEXT(nd)','*GET,rf,NODE,nd,RF,FZ','fr0=fr0+rf','*ENDDO',
        'ALLSEL,ALL','CMSEL,S,COHESIVE','ETABLE,ERAS','ETABLE,TN,SS,X','ETABLE,T1,SS,XY','ETABLE,T2,SS,XZ','ETABLE,DMGEN,SEND,DAMAGE',
        'dmgmax=0','tnmax=0','ttmax=0','*GET,nn,ELEM,0,COUNT','ee=0','*DO,j,1,nn','ee=ELNEXT(ee)',
        '*GET,dd,ELEM,ee,ETAB,DMGEN','*GET,tn,ELEM,ee,ETAB,TN','*GET,t1,ELEM,ee,ETAB,T1','*GET,t2,ELEM,ee,ETAB,T2',
        'dmgmax=MAX(dmgmax,dd)','tnmax=MAX(tnmax,tn)','ttmax=MAX(ttmax,SQRT(t1*t1+t2*t2))','*ENDDO',
        '*VWRITE,tm,fr,fr0,dmgmax,tnmax,ttmax',"(6(E24.16,','))",'ALLSEL,ALL','*IF,ii,LT,nsets,THEN','SET,NEXT','*ENDIF','*ENDDO','*CFCLOS',
        '*CFOPEN,node_last,csv','nd=0','*GET,nn,NODE,0,COUNT','*DO,j,1,nn','nd=NDNEXT(nd)',
        '*GET,ux,NODE,nd,U,X','*GET,uy,NODE,nd,U,Y','*GET,uz,NODE,nd,U,Z','*VWRITE,nd,ux,uy,uz',"(4(E24.16,','))",'*ENDDO','*CFCLOS',
        'CMSEL,S,COHESIVE','ETABLE,REFL','*CFOPEN,interface_last,csv','ee=0','*GET,nn,ELEM,0,COUNT','*DO,j,1,nn','ee=ELNEXT(ee)',
        '*GET,tn,ELEM,ee,ETAB,TN','*GET,t1,ELEM,ee,ETAB,T1','*GET,t2,ELEM,ee,ETAB,T2','*GET,de,ELEM,ee,ETAB,DMGEN',
        '*VWRITE,ee,tn,t1,t2,de',"(5(E24.16,','))",'*ENDDO','*CFCLOS','ALLSEL,ALL','FINISH','/EXIT,NOSAVE']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('tag');p.add_argument('mode',choices=['cf_epoxy','epoxy_aluminium','ply_ply']);p.add_argument('--thou',type=float,required=True)
    p.add_argument('--mesh',type=float,default=2.5);p.add_argument('--pull-mm',type=float,default=.45);p.add_argument('--step',type=float,default=.02)
    a=p.parse_args();cache=ROOT/'.runtime'/f'forward_mesh_t{a.thou:g}_h{a.mesh:g}.json'
    prepare(a.tag,a.mode,a.thou*.0254,a.mesh,a.pull_mm,a.step,cache)
