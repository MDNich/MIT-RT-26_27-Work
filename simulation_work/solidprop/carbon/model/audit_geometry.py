"""Import the supplied STEP B-reps and independently verify annular volumes.

Requires gmsh/OpenCASCADE; records dimensions in mm after explicit unit import.
This is a CAD audit, not a finite-element solve.
"""
import hashlib
import json
import math
import re
from pathlib import Path
import gmsh

ROOT = Path(__file__).resolve().parents[1]

def main():
    records = []
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal', 0)
        for path in sorted((ROOT/'inputs/geometry').glob('*.STEP')):
            source = path.read_text()
            assert "'INCH'" in source
            radii = sorted(set(float(x) * 25.4 for x in re.findall(
                r"CYLINDRICAL_SURFACE\s*\(\s*'[^']*'\s*,\s*#\d+\s*,\s*([-+\d.Ee]+)", source)))
            assert len(radii) == 2, radii
            gmsh.clear()
            gmsh.option.setString('Geometry.OCCTargetUnit', 'MM')
            gmsh.model.occ.importShapes(str(path))
            gmsh.model.occ.synchronize()
            bodies = gmsh.model.getEntities(3)
            assert len(bodies) == 1, bodies
            bbox = gmsh.model.getBoundingBox(-1, -1)
            length = bbox[4] - bbox[1]
            volume = gmsh.model.occ.getMass(*bodies[0])
            expected = math.pi * (radii[1]**2-radii[0]**2) * 1219.2
            assert abs(length-1219.2) < 1e-4
            assert math.isclose(volume,expected,rel_tol=1e-8)
            records.append(dict(file=str(path.relative_to(ROOT)), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                solids=len(bodies), faces=len(gmsh.model.getEntities(2)), axis='global Y',
                                length_mm=1219.2, inner_diameter_mm=2*radii[0], outer_diameter_mm=2*radii[1],
                                wall_thickness_mm=radii[1]-radii[0], cad_volume_mm3=volume,
                                analytic_volume_mm3=expected, relative_volume_error=abs(volume/expected-1),
                                bounding_box_mm=bbox, interpretation='Phenolic liner only; no CFRP or aluminium end fittings',
                                evidence_class='CAD-only', passed=True))
    finally:
        gmsh.finalize()
    (ROOT/'validation/geometry_audit.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(records,indent=2))

if __name__ == '__main__':
    main()
