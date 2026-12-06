"""Resolve the user's FAR plus-code center and prepare its projected map request.

Coordinate conversion only. This script does not invoke any simulation.
Requires openlocationcode, mgrs and pyproj (see inputs/far/site.json for versions).
"""
from pathlib import Path
import importlib.metadata
import hashlib
import json
from openlocationcode import openlocationcode as olc
import mgrs
from pyproj import CRS, Transformer

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT/'inputs/far'
(folder/'imagery').mkdir(parents=True, exist_ok=True)
reference = {'latitude':35.34723084964506, 'longitude':-117.81006429132387,
             'source':'https://www.faroutlaunch.org/about-far'}
full = olc.recoverNearest('85WR+VP', reference['latitude'], reference['longitude'])
area = olc.decode(full)
lat, lon = area.latitudeCenter, area.longitudeCenter
assert olc.encode(lat, lon, 10) == full
code = mgrs.MGRS().toMGRS(lat, lon, MGRSPrecision=5)
east, north = Transformer.from_crs(4326,32611,always_xy=True).transform(lon,lat)
assert code == f'11SMV{int(east)%100000:05d}{int(north)%100000:05d}'
site = {'label':'FAR', 'display_only':True,
        'input_plus_code':'85WR+VP Randsburg, California', 'full_plus_code':full,
        'latitude':lat, 'longitude':lon, 'mgrs':code,
        'mgrs_spaced':f'{code[:3]} {code[3:5]} {code[5:10]} {code[10:]}',
        'point_convention':'Center of supplied plus-code cell; MGRS at 1 m grid resolution',
        'plus_code_cell':{'south':area.latitudeLo,'north':area.latitudeHi,
                          'west':area.longitudeLo,'east':area.longitudeHi},
        'recovery_reference':reference,
        'utm':{'epsg':32611,'easting_m':east,'northing_m':north},
        'algorithm_reference':'https://github.com/google/open-location-code',
        'versions':{p:importlib.metadata.version(p) for p in ['openlocationcode','mgrs','pyproj']},
        'simulation_source':'Existing URRG simulation offsets; no simulation rerun',
        'landing_results_sha256':hashlib.sha256((ROOT/'results/landing-results.jsonl').read_bytes()).hexdigest()}
(folder/'site.json').write_text(json.dumps(site,indent=2)+'\n')
crs = CRS.from_proj4(f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs')
sr = {'wkt':crs.to_wkt(version='WKT1_ESRI')}
original = json.loads((ROOT/'inputs/imagery/request.json').read_text())
request = {'url':original['url'], 'parameters':dict(original['parameters'])}
request['parameters'].update(bboxSR=json.dumps(sr),imageSR=json.dumps(sr),
                             bbox='-30000,-30000,30000,30000',size='3000,3000')
request_path = folder/'imagery/request.json'
cached = json.loads(request_path.read_text()) if request_path.exists() else None
if cached is None or cached.get('parameters') != request['parameters']:
    request_path.write_text(json.dumps(request,indent=2)+'\n')
print(json.dumps(site,indent=2))
