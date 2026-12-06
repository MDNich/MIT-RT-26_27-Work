"""Preserve the same paired draws and flight assumptions; change mean wind only."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT.parent / 'iris_recovery_20mph_solverfix_20261206'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['booster_17_cdr.eng', 'sustainer_4_cdr.eng']:
    shutil.copy2(PREVIOUS/'inputs'/name, ROOT/'inputs'/name)
# Keep the supplied archive unchanged; omit only cached plot data for batch loading.
source_ork = ROOT/'inputs/20267.twostager.iteration6.ork'
xml = ET.fromstring(zipfile.ZipFile(source_ork).read('rocket.ork'))
sim = xml.find('./simulations/simulation')
assert len(xml.findall('./simulations/simulation')) == 1
conditions = sim.find('conditions')
settings = {k:float(conditions.findtext(k)) for k in
            ['launchlatitude','launchlongitude','launchaltitude','launchrodlength']}
settings['geodeticmethod'] = conditions.findtext('geodeticmethod')
settings['atmosphere'] = {v.tag:float(v.text) for v in conditions.find('atmosphere')}
physics_before = ET.tostring(xml.find('rocket'))
conditions_before = ET.tostring(conditions)
for flightdata in sim.findall('flightdata'):sim.remove(flightdata)
sim.set('status','notsimulated')
for custom in xml.findall('datatypes'):xml.remove(custom)
assert ET.tostring(xml.find('rocket')) == physics_before
assert ET.tostring(conditions) == conditions_before
with zipfile.ZipFile(ROOT/'inputs/Iris-iteration6-compute.ork','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('rocket.ork',ET.tostring(xml,encoding='utf-8',xml_declaration=True))
(ROOT/'inputs/flight-settings.json').write_text(json.dumps(settings,indent=2)+'\n')
rows = list(csv.DictReader((PREVIOUS/'inputs/wind-cases.csv').open()))
assert len(rows) == 2000
original_mean_fts = 20*5280/3600
for mean in [20, 25]:
    scenario = ROOT/f'scenarios/{mean}fts'
    (scenario/'inputs').mkdir(parents=True, exist_ok=True)
    (scenario/'results').mkdir(exist_ok=True)
    (scenario/'figures').mkdir(exist_ok=True)
    target = scenario/'inputs/wind-cases.csv'
    with target.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        for original in rows:
            row = dict(original)
            row['regime'] = f'mean{mean}fts'
            row['wind10_mps'] = float(row['wind10_mps'])*mean/original_mean_fts
            writer.writerow(row)
    (scenario/'inputs/scenario.json').write_text(json.dumps({
        'nominal_mean_reference_wind_fts':mean, 'reference_height_m':10,
        'reference_height_miles':10/1609.344, 'wind_cases':2000,
        'wind_source_sha256':sha(PREVIOUS/'inputs/wind-cases.csv'),
        'wind_cases_sha256':sha(target), 'speed_scale_from_previous':mean/original_mean_fts,
        'directions_shear_and_turn_unchanged':True, 'temporal_turbulence_fts':0,
        'effective_launch_guide_ft':20, 'map_only_relocation_to_far':False,
        'simulation_launch_latitude':settings['launchlatitude'],
        'simulation_launch_longitude':settings['launchlongitude'],
        'simulation_ground_elevation_m':settings['launchaltitude'],
    }, indent=2)+'\n')
provenance = json.loads((PREVIOUS/'inputs/provenance.json').read_text())
provenance['inputs'] = {str(p.relative_to(ROOT/'inputs')):sha(p)
                       for p in sorted((ROOT/'inputs').rglob('*')) if p.is_file() and p.name!='provenance.json'}
provenance['rocket_source_path'] = 'User attachment: 20267.twostager.iteration6.ork'
provenance['rocket_source_commit'] = None
provenance['rocket_source_sha256'] = sha(source_ork)
provenance['compute_copy_omissions'] = ['cached flightdata', 'output-only Dynamic Pressure custom expression']
provenance['rocket_geometry_and_conditions_xml_unchanged'] = True
provenance['parent_study'] = PREVIOUS.name
provenance['parent_study_commit'] = '106456ace8e0e6fa96347f162255ab2483c7b526'
provenance['wind_transform'] = 'Scale reference speeds by nominal mean / (20 mph in ft/s); preserve all 2000 normalized draws, directions, shear and turn.'
provenance.pop('supersedes', None)
(ROOT/'inputs/provenance.json').write_text(json.dumps(provenance, indent=2)+'\n')
print('Prepared 2,000 paired wind cases each at nominal means 20 and 25 ft/s.')
