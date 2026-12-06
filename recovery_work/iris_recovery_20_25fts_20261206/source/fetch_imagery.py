"""Replay the archived USGS export request; rendering normally uses the cached JPEG.

The source is public USGS/USDA orthoimagery, primarily aerial photography. This
is not a generated satellite image. The original export request fixes the
ground projection and coverage, so no map-library defaults enter the plot.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import io
import json
import ssl
import urllib.parse
import urllib.request
import certifi
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument('--folder', default='inputs/imagery', help='Cache directory relative to the study root')
p.add_argument('--image-name', default='urrg-ortho.jpg')
p.add_argument('--refresh', action='store_true', help='Fetch a new image even if cached')
p.add_argument('--half-width-m', type=float, help='Change the square export half-width in metres')
p.add_argument('--pixels', type=int, default=2000, help='Square image size when changing coverage')
a = p.parse_args()
folder = ROOT / a.folder
image = folder / a.image_name
if image.exists() and not a.refresh and a.half_width_m is None:
    print('Using archived image:', image)
    raise SystemExit(0)
request = json.loads((folder / 'request.json').read_text())
if a.half_width_m is not None:
    if not 0 < a.half_width_m or not 256 <= a.pixels <= 4096:
        raise ValueError('Expected positive extent and 256--4096 pixels')
    h = a.half_width_m
    request['parameters']['bbox'] = f'{-h},{-h},{h},{h}'
    request['parameters']['size'] = f'{a.pixels},{a.pixels}'
    sr = json.dumps(request['response']['extent']['spatialReference'])
    request['parameters'].update(bboxSR=sr, imageSR=sr)
url = request['url'] + '?' + urllib.parse.urlencode(request['parameters'])
tls = ssl.create_default_context(cafile=certifi.where())
with urllib.request.urlopen(url, timeout=120, context=tls) as response:
    exported = json.load(response)
if 'error' in exported:
    raise RuntimeError(exported['error'])
box = [float(x) for x in request['parameters']['bbox'].split(',')]
old_extent = dict(zip(['xmin', 'ymin', 'xmax', 'ymax'], box))
for key in ['xmin', 'xmax', 'ymin', 'ymax']:
    if abs(exported['extent'][key] - old_extent[key]) > 1e-6:
        raise ValueError(f'USGS returned a different ground extent: {key}')
with urllib.request.urlopen(exported['href'], timeout=120, context=tls) as response:
    data = response.read()
if not data.startswith(b'\xff\xd8\xff'):
    raise ValueError('Expected a JPEG image')
with Image.open(io.BytesIO(data)) as decoded:
    decoded.load()  # Reject a truncated service response before replacing the cache.
    if decoded.size != (exported['width'], exported['height']):
        raise ValueError('Image dimensions do not match the export metadata')
image.write_bytes(data)
request.update(response=exported,
               retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               imagery_sha256=hashlib.sha256(data).hexdigest())
(folder / 'request.json').write_text(json.dumps(request, indent=2) + '\n')
print('Downloaded georeferenced USGS imagery:', image)
