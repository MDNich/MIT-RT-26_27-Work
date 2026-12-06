"""USGS map request centered on the iteration 6 ORK's actual FAR launch point."""
from pathlib import Path
import json
import mgrs
from openlocationcode import openlocationcode as olc
from pyproj import CRS

ROOT=Path(__file__).resolve().parents[1]
settings=json.loads((ROOT/'inputs/flight-settings.json').read_text())
lat,lon=settings['launchlatitude'],settings['launchlongitude']
code=mgrs.MGRS().toMGRS(lat,lon,MGRSPrecision=5)
site={'label':'FAR launch pad (iteration 6 ORK)', 'latitude':lat, 'longitude':lon,
      'ground_elevation_m':settings['launchaltitude'], 'mgrs':code,
      'mgrs_spaced':f'{code[:3]} {code[3:5]} {code[5:10]} {code[10:]}',
      'full_plus_code':olc.encode(lat,lon,10), 'display_only':False,
      'source':'Launch conditions in supplied 20267.twostager.iteration6.ork',
      'previous_user_reference':'857485WR+VP; 11S MV 26563 11845',
      'previous_reference_used_for_launch':False}
folder=ROOT/'inputs/far-launch'
(folder/'imagery').mkdir(parents=True,exist_ok=True)
(folder/'site.json').write_text(json.dumps(site,indent=2)+'\n')
projection=CRS.from_proj4(f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs')
sr=json.dumps({'wkt':projection.to_wkt('WKT1_ESRI')})
request={'url':'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export',
         'parameters':{'bbox':'-30000,-30000,30000,30000', 'bboxSR':sr,'imageSR':sr,
                       'size':'3000,3000','format':'jpg','dpi':150,'f':'json'}}
target=folder/'imagery/request.json'
if not target.exists() or json.loads(target.read_text())['parameters']!=request['parameters']:
    target.write_text(json.dumps(request,indent=2)+'\n')
print(json.dumps(site,indent=2))
