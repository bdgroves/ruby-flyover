"""Half-meter ground for the squares the camera flies low over, on GitHub Actions: close.py k n
Per 500 m square (plus an 8 m margin), straight from the lidar points and the full-resolution photo:
  q_{x}_{y}_g.tif  bare ground, uint16 centimeters above the tag 'offset'
  q_{x}_{y}_d.tif  highest return, same frame
  q_{x}_{y}_i.png  mean strength of the first returns, a picture with no shadows in it
  q_{x}_{y}_c.jpg / _nir.jpg  aerial photo at 0.5 m"""
import json, os, sys, time
from pathlib import Path
import numpy as np, pdal, rasterio, requests
from PIL import Image
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_bounds
from shapely.geometry import box as B, shape
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='6', GDAL_HTTP_RETRY_DELAY='3', VSI_CACHE='TRUE')
O = Path('out'); O.mkdir(exist_ok=True); EPT = 'https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{}/ept.json'; M = 8; S = 500 + 2 * M; NP = S * 2
LL = Transformer.from_crs(C.CRS, 4326, always_xy=True); WM = Transformer.from_crs(C.CRS, 3857, always_xy=True)
for q in range(5):
    try: feats = requests.get('https://raw.githubusercontent.com/hobu/usgs-lidar/master/boundaries/resources.geojson', timeout=120).json()['features']; break
    except Exception as ex: print(ex); time.sleep(10)
FE = [(0 if 'EastCentral' in f['properties']['name'] else 1 if 'USFSR4' in f['properties']['name'] else 2, f['properties']['name'], shape(f['geometry'])) for f in feats]
def projects(x, y):
    a, b = LL.transform([x, x + S], [y, y + S]); bx = B(a[0], b[0], a[1], b[1]); return sorted((r, -g.intersection(bx).area / bx.area, n) for r, n, g in FE if g.intersects(bx))
def grids(name, x, y):
    p = 4; xs, ys = WM.transform([x - p, x + S + p, x - p, x + S + p], [y - p, y - p, y + S + p, y + S + p]); b = f'([{x},{x + S - .25}],[{y},{y + S - .25}])'
    pipe = [{'type': 'readers.ept', 'filename': EPT.format(name), 'threads': 6, 'bounds': f'([{min(xs)},{max(xs)}],[{min(ys)},{max(ys)}])'}, {'type': 'filters.reprojection', 'out_srs': C.CRS}]
    pl = pdal.Pipeline(json.dumps({'pipeline': pipe})); n = pl.execute()
    if not n: return None, 0
    a = pl.arrays[0]; ok = (a['X'] > x - p) & (a['X'] < x + S + p) & (a['Y'] > y - p) & (a['Y'] < y + S + p) & ~np.isin(a['Classification'], (7, 18, 9)); a = a[ok]; gr = a[a['Classification'] == 2]
    if len(gr) < 1000: return None, 0
    def one(arr, how, r, dim='Z', win=0):
        f = '/tmp/one.tif'; Path(f).unlink(missing_ok=True); q = {'type': 'writers.gdal', 'filename': f, 'resolution': .5, 'output_type': how, 'radius': r, 'window_size': win, 'nodata': -9999, 'data_type': 'float32', 'bounds': b, 'dimension': dim, 'override_srs': C.CRS}
        pdal.Pipeline(json.dumps({'pipeline': [q]}), arrays=[arr]).execute()
        with rasterio.open(f) as s: v = s.read(1)
        return np.where(v == -9999, np.nan, v)
    out = [one(gr, 'idw', .75, win=5), one(a, 'max', .45), one(a[a['ReturnNumber'] == 1], 'mean', .6, 'Intensity', 2)]
    assert out[0].shape == (NP, NP), out[0].shape
    return out, len(a)
def photo(x, y):
    import planetary_computer, pystac_client
    T = from_origin(x, y + S, .5, .5); out = np.zeros((4, NP, NP), 'u1'); have = np.zeros((NP, NP), bool); bb = transform_bounds(C.CRS, 'EPSG:4326', x, y, x + S, y + S); src = []
    for q in range(5):
        try: it = sorted(pystac_client.Client.open('https://planetarycomputer.microsoft.com/api/stac/v1', modifier=planetary_computer.sign_inplace).search(collections=['naip'], bbox=bb).items(), key=lambda i: i.datetime, reverse=True); break
        except Exception as ex: print('pc', ex, flush=True); time.sleep(15)
    for i in it:
        if have.mean() > .9999: break
        a = np.zeros((4, NP, NP), 'u1')
        for q in range(4):
            try:
                with rasterio.open(i.assets['image'].href) as s: reproject(rasterio.band(s, [1, 2, 3, 4]), a, dst_transform=T, dst_crs=C.CRS, resampling=Resampling.cubic, dst_nodata=0); rs = round(s.res[0], 2)
                break
            except Exception as ex: print('retry', ex, flush=True); time.sleep(6)
        new = (a[:3].max(0) > 0) & ~have
        if new.any(): out[:, new] = a[:, new]; have |= new; src.append([str(i.datetime), rs, round(float(new.mean()), 3)])
    return out, src
def save(z, off, T, name):
    v = np.where(np.isfinite(z), np.clip(np.round((z - off) * 100), 0, 65534), 65535).astype('u2')
    with rasterio.open(O / name, 'w', driver='GTiff', width=NP, height=NP, count=1, dtype='uint16', crs=C.CRS, transform=T, nodata=65535, compress='deflate', predictor=2, zlevel=9, tiled=True) as d: d.write(v, 1); d.update_tags(offset=str(off))
k, n = int(sys.argv[1]), int(sys.argv[2]); log = []
for j, (x0, y0, *_) in enumerate(json.loads((C.HERE / 'close_tiles.json').read_text())):
    if j % n != k: continue
    x, y, t0 = x0 - M, y0 - M, time.time(); got = None; pts = 0
    for at in range(4):
        try:
            for _, _, nm in projects(x, y):
                g, a = grids(nm, x, y)
                if g is None: continue
                pts += a
                if got is None: got = g
                else:
                    m = ~np.isfinite(got[0]) & np.isfinite(g[0])
                    for u in range(3): got[u][m] = g[u][m]
                if np.isfinite(got[0]).mean() > .9: break
            break
        except Exception as ex: print('retry', x0, y0, ex, flush=True); time.sleep(10)
    if got is None:
        print('no lidar', x0, y0, flush=True)
        if not log: sys.exit(2)                    # nothing worked yet: stop here rather than fail all the way down
        continue
    g, d, it = got; T = from_origin(x, y + S, .5, .5); off = float(np.floor(np.nanmin(g)) - 2); nm = f'q_{x0}_{y0}'; save(g, off, T, nm + '_g.tif'); save(d, off, T, nm + '_d.tif')
    hi = float(np.nanpercentile(it, 99.5)); Image.fromarray(np.nan_to_num(np.clip(it / hi, 0, 1) * 255).astype('u1')).save(O / (nm + '_i.png')); p, src = photo(x, y)
    Image.fromarray(np.moveaxis(p[:3], 0, -1)).save(O / (nm + '_c.jpg'), quality=95, subsampling=0); Image.fromarray(p[3]).save(O / (nm + '_nir.jpg'), quality=90)
    log.append(dict(x=x0, y=y0, points=int(pts), per_m2=round(pts / S / S, 1), ground=round(float(np.isfinite(g).mean()), 3), photo=src, ihi=hi)); print('=', log[-1], round(time.time() - t0), 's', flush=True)
json.dump(log, open(O / f'close_log_{k}.json', 'w'))
