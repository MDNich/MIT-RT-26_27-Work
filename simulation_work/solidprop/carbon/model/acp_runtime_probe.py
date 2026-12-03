"""Execute with ACP.exe -b 1. Runtime probe only; no engineering material model."""
import json
import os
import traceback

# ACP executes scripts in its embedded console without defining __file__.
# The launcher supplies an isolated working directory.
root = os.getcwd()
out = os.path.join(root, 'acp_runtime_receipt.json')
record = {'kind': 'ACP native scripting probe', 'engineering_solve': False}
try:
    record['database_type'] = str(type(db))
    mesh_path = os.path.join(root, 'booster_reference.cdb')
    model = db.import_model(name='booster_reference_pending_layup', path=mesh_path,
                            format='ansys:cdb', convert_section_data=False,
                            ignored_entities=['materials','shell_sections'],
                            unit_system_type='mks', reference_surface_input_unit_system_type='mks')
    record['model_name'] = model.name
    record['model_type'] = str(type(model))
    record['model_methods'] = [x for x in dir(model) if any(k in x.lower() for k in ('import','export','save','material','fabric','rosette','selection','ply','solid')) and not x.startswith('_')]
    rosette = model.create_rosette(name='Axial_reference', origin=(0,0,0),
                                    dir1=(0,1,0), dir2=(1,0,0), rosette_type='PARALLEL')
    record['unit_system'] = str(model.unit_system)
    assert 'undefined' not in record['unit_system'].lower()
    record['element_sets'] = list(model.element_sets.keys())
    record['normals'] = model.mesh_query('normals','centroid').tolist()
    record['centroids'] = model.mesh_query('coordinates','centroid').tolist()
    record['has_design_layup'] = False
    model.save(os.path.join(root,'booster_reference.acph5'))
    record['passed'] = True
except Exception:
    record['passed'] = False
    record['traceback'] = traceback.format_exc()
finally:
    with open(out,'w') as f:
        json.dump(record,f,indent=2)
