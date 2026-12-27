"""Lines and points for the whole-crest flight: the trail, lakes, creeks, peaks, roads, and the list of lidar tiles.
Runs on GitHub Actions (the map servers can't be reached from a chat session)."""
import json, time
from pathlib import Path
import requests

OUT = Path('out/vectors'); OUT.mkdir(parents=True, exist_ok=True)
S, W, N, E = 40.22, -115.68, 40.76, -115.16
H = {'User-Agent': 'map-data-fetch/1.0'}


def overpass(q, name):
    for k in range(6):
        for host in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
            try:
                r = requests.post(host, data={'data': q}, headers=H, timeout=240)
                if r.ok:
                    d = r.json(); (OUT / name).write_text(json.dumps(d)); print('=', name, len(d['elements']), flush=True); return
                print(host, r.status_code, r.text[:200], flush=True)
            except Exception as e:
                print(host, e, flush=True)
        time.sleep(20)
    print('= FAILED', name)


bb = f'({S},{W},{N},{E})'
overpass(f'[out:json][timeout:200];(relation["route"~"hiking|foot"]{bb};way["highway"~"path|footway|track|unclassified|residential|tertiary|secondary|primary"]{bb};);out body geom;', 'osm_ways.json')
overpass(f'[out:json][timeout:200];(way["natural"="water"]{bb};relation["natural"="water"]{bb};way["natural"="wetland"]{bb};relation["natural"="wetland"]{bb};way["waterway"]["name"]{bb};);out body geom;', 'osm_water.json')
overpass(f'[out:json][timeout:200];(node["natural"~"peak|saddle|spring|cliff"]{bb};node["mountain_pass"]{bb};node["place"]{bb};node["tourism"]{bb};node["highway"="trailhead"]{bb};way["tourism"]{bb};);out body center;', 'osm_points.json')


def arc(url, name, where='1=1', fields='*'):
    p = dict(where=where, geometry=f'{W},{S},{E},{N}', geometryType='esriGeometryEnvelope', inSR=4326, outSR=4326,
             spatialRel='esriSpatialRelIntersects', outFields=fields, f='geojson', returnGeometry='true')
    try:
        d = requests.get(url + '/query', params=p, headers=H, timeout=180).json()
        (OUT / name).write_text(json.dumps(d)); print('=', name, len(d.get('features', [])), d.get('error', ''), flush=True)
    except Exception as e:
        print('= FAILED', name, e, flush=True)


arc('https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_TrailNFSPublish_01/MapServer/0', 'usfs_trails.geojson')
arc('https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/12', 'nhd_waterbody.geojson')

try:
    r = requests.get('https://tnmaccess.nationalmap.gov/api/v1/products', headers=H, timeout=180,
                     params={'datasets': 'Digital Elevation Model (DEM) 1 meter', 'bbox': f'{W},{S},{E},{N}', 'max': 500, 'outputFormat': 'JSON'})
    keep = [{k: i.get(k) for k in ('title', 'publicationDate', 'downloadURL', 'sizeInBytes', 'boundingBox')} for i in r.json()['items']]
    (OUT / 'dem1m.json').write_text(json.dumps(keep, indent=1)); print('= 1 m DEM tiles', len(keep))
    for i in sorted(keep, key=lambda i: i['title']):
        print('  ', i['title'], i['publicationDate'], round((i['sizeInBytes'] or 0) / 1e6), 'MB')
except Exception as e:
    print('= FAILED tnm', e)
try:
    r = requests.get('https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/identify', headers=H, timeout=120,
                     params={'geometry': json.dumps({'x': -115.45, 'y': 40.47, 'spatialReference': {'wkid': 4326}}), 'geometryType': 'esriGeometryPoint',
                             'returnCatalogItems': 'true', 'returnGeometry': 'false', 'f': 'json'})
    (OUT / 'identify.json').write_text(r.text)
    for f in r.json().get('catalogItems', {}).get('features', []):
        print('  3DEP item', {k: f['attributes'].get(k) for k in ('Name', 'LowPS', 'ProductName', 'title', 'acquisitiondate')})
except Exception as e:
    print('identify', e)
