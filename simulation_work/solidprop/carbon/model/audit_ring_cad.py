"""Read native SolidWorks STEP exports with OpenCASCADE; CAD-only evidence."""
from pathlib import Path
import json, hashlib
import numpy as np
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir

ROOT=Path(__file__).resolve().parents[1]
def pt(p): return [p.X(),p.Y(),p.Z()]
def main():
    records=[]
    native=json.loads((ROOT/'runs/ring_cad_export_004/cad_export.json').read_text())
    for path in sorted((ROOT/'inputs/geometry/end_rings_20261204').glob('*.STEP')):
        reader=STEPControl_Reader();assert reader.ReadFile(str(path))==IFSelect_RetDone
        reader.TransferRoots();shape=reader.OneShape()
        props=GProp_GProps();BRepGProp.VolumeProperties_s(shape,props)
        row={'source':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
             'evidence_class':'CAD-only','units':'mm (OpenCASCADE default STEP import)','volume_mm3':props.Mass(),'centroid_mm':pt(props.CentreOfMass()),'faces':[]}
        it=TopExp_Explorer(shape,TopAbs_FACE)
        while it.More():
            face=TopoDS.Face(it.Current());s=BRepAdaptor_Surface(face)
            f={'index':len(row['faces'])+1,'type':str(s.GetType())}
            sp=GProp_GProps();BRepGProp.SurfaceProperties_s(face,sp);f.update(area_mm2=sp.Mass(),centroid_mm=pt(sp.CentreOfMass()))
            if 'Cylinder' in f['type']:
                c=s.Cylinder();f.update(radius_mm=c.Radius(),axis_point_mm=pt(c.Location()),axis_direction=pt(c.Axis().Direction()))
            elif 'Plane' in f['type']:
                c=s.Plane();f.update(plane_point_mm=pt(c.Location()),normal=pt(c.Axis().Direction()))
            elif 'Cone' in f['type']:
                c=s.Cone();f.update(reference_radius_mm=c.RefRadius(),semi_angle_rad=c.SemiAngle(),axis_point_mm=pt(c.Location()),axis_direction=pt(c.Axis().Direction()))
            row['faces'].append(f);it.Next()
        section=BRepAlgoAPI_Section(shape,gp_Pln(gp_Pnt(0,0,0),gp_Dir(0,0,1)),False);section.Build();assert section.IsDone()
        it=TopExp_Explorer(section.Shape(),TopAbs_EDGE);row['section_xy_mm']=[]
        while it.More():
            c=BRepAdaptor_Curve(TopoDS.Edge(it.Current()))
            row['section_xy_mm'].append([pt(c.Value(float(t))) for t in np.linspace(c.FirstParameter(),c.LastParameter(),41)])
            it.Next()
        sw=next(p for p in native['parts'] if Path(p['source']).stem==path.stem)
        row['solidworks_volume_mm3']=sw['solid_bodies'][0]['mass_properties_at_unit_density'][3]*1e9
        row['volume_relative_difference']=row['volume_mm3']/row['solidworks_volume_mm3']-1
        assert abs(row['volume_relative_difference'])<1e-5
        records.append(row)
    (ROOT/'validation/ring_cad_audit_20261204.json').write_text(json.dumps(records,indent=2)+'\n')
    for r in records:
        print(r['source'],'V=',r['volume_mm3'])
        for f in r['faces']:
            print(f['index'],f['type'].split('.')[-1], 'area',round(f['area_mm2'],3),'center',[round(x,4) for x in f['centroid_mm']],
                  'radius',round(f['radius_mm'],4) if 'radius_mm' in f else '')
        print('Section edge endpoints:', [[np.round(e[0],5).tolist(),np.round(e[-1],5).tolist()] for e in r['section_xy_mm'] if min(p[1] for p in e)>-1e-5])
if __name__=='__main__':main()
