"""Every tree the laser hit within reach of the trail: tallest return over the bare ground, kept where the photo is green.
Per 2 km tile: trees_{x}_{y}.npy, uint16 rows of x, y (0.1 m from the tile corner), height (cm), greenness (0-255)."""
import json, sys, time
from pathlib import Path
import numpy as np, rasterio, requests, pdal
from pyproj import Transformer
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.geometry import box as B, shape
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
O = Path('out'); O.mkdir(exist_ok=True); EPT = 'https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{}/ept.json'
LL = Transformer.from_crs(C.CRS, 4326, always_xy=True); WM = Transformer.from_crs(C.CRS, 3857, always_xy=True)
for k in range(5):
    try: feats = requests.get('https://raw.githubusercontent.com/hobu/usgs-lidar/master/boundaries/resources.geojson', timeout=120).json()['features']; break
    except Exception as ex: print(ex); time.sleep(10)
def projects(x, y):
    a, b = LL.transform([x, x + 2000], [y, y + 2000]); bx = B(a[0], b[0], a[1], b[1]); h = []
    for f in feats:
        n = f['properties']['name']; g = shape(f['geometry'])
        if g.intersects(bx): h.append((0 if 'EastCentral' in n else 1 if 'USFSR4' in n else 2, -g.intersection(bx).area / bx.area, n))
    return sorted(h)
def naip4(x, y):
    import planetary_computer, pystac_client; from rasterio.warp import reproject, transform_bounds; from rasterio.enums import Resampling
    T = from_origin(x, y + 2000, 1, 1); out = np.zeros((4, 2000, 2000), 'u1'); have = np.zeros((2000, 2000), bool); bb = transform_bounds(C.CRS, 'EPSG:4326', x, y, x + 2000, y + 2000)
    for k in range(5):
        try: it = sorted(pystac_client.Client.open('https://planetarycomputer.microsoft.com/api/stac/v1', modifier=planetary_computer.sign_inplace).search(collections=['naip'], bbox=bb).items(), key=lambda i: i.datetime, reverse=True); break
        except Exception as ex: print('pc', ex); time.sleep(15)
    for i in it:
        if have.all(): break
        a = np.zeros((4, 2000, 2000), 'u1')
        with rasterio.open(i.assets['image'].href) as s: reproject(rasterio.band(s, [1, 2, 3, 4]), a, dst_transform=T, dst_crs=C.CRS, resampling=Resampling.average, dst_nodata=0)
        new = (a[:3].max(0) > 0) & ~have; out[:, new] = a[:, new]; have |= new
    return out.astype('f4')
def grid(name, x, y, cls, how, tmp):
    p = 6; xs, ys = WM.transform([x - p, x + 2000 + p, x - p, x + 2000 + p], [y - p, y - p, y + 2000 + p, y + 2000 + p])
    pipe = [{'type': 'readers.ept', 'filename': EPT.format(name), 'threads': 6, 'bounds': f'([{min(xs)},{max(xs)}],[{min(ys)},{max(ys)}])'}, {'type': 'filters.range', 'limits': cls}, {'type': 'filters.reprojection', 'out_srs': C.CRS}, {'type': 'filters.crop', 'bounds': f'([{x - p},{x + 2000 + p}],[{y - p},{y + 2000 + p}])'},
            {'type': 'writers.gdal', 'filename': tmp, 'resolution': 1, 'output_type': how, 'radius': 1.6 if how == 'idw' else .71, 'window_size': 4 if how == 'idw' else 0, 'nodata': -9999, 'data_type': 'float32', 'bounds': f'([{x},{x + 1999.5}],[{y},{y + 1999.5}])'}]
    n = pdal.Pipeline(json.dumps({'pipeline': pipe})).execute()
    if not n or not Path(tmp).exists(): return None, 0
    with rasterio.open(tmp) as s: z = s.read(1)
    Path(tmp).unlink(); return np.where(z == -9999, np.nan, z), n
k, n = int(sys.argv[1]), int(sys.argv[2]); log = []
for j, (x, y) in enumerate(C.corridor()):
    if j % n != k: continue
    t0 = time.time()
    for at in range(3):
        try:
            g = d = None; np_ = 0; pr = projects(x, y)
            for _, _, nm in pr:
                g1, a = grid(nm, x, y, 'Classification[2:2]', 'idw', '/tmp/g.tif')
                if g1 is None: continue
                d1, b = grid(nm, x, y, 'Classification![7:7],Classification![18:18],Classification![9:9]', 'max', '/tmp/d.tif'); np_ += b
                if g is None: g, d = g1, d1
                else: m = ~np.isfinite(g) & np.isfinite(g1); g[m] = g1[m]; m = ~np.isfinite(d) & np.isfinite(d1); d[m] = d1[m]
                if np.isfinite(g).mean() > .97: break
            break
        except Exception as ex: print('retry', x, y, ex, flush=True); time.sleep(10)
    if g is None: print('no lidar', x, y); continue
    idx = ndi.distance_transform_edt(~np.isfinite(g), return_distances=False, return_indices=True); g = g[tuple(idx)]; h = np.where(np.isfinite(d), d - g, 0); gy, gx = np.gradient(ndi.gaussian_filter(g, 1.5)); sl = np.hypot(gx, gy); h = np.clip(h - .9 * sl, 0, 45); h[h > 38] = 0
    a = naip4(x, y); nd = (a[3] - a[0]) / (a[3] + a[0] + 1); nd = ndi.uniform_filter(nd, 5); s = ndi.gaussian_filter(h, .8); big = ndi.maximum_filter(s, 5); mid = ndi.maximum_filter(s, 3); top = np.where(h > 9, s == big, s == mid) & (s > 1.3) & (h > 1.8) & (nd > .06) & (sl < 1.6)
    r, c = np.nonzero(top); hh = ndi.maximum_filter(h, 3)[r, c]; o = np.c_[(c + .5) * 10, (2000 - r - .5) * 10, np.clip(hh * 100, 0, 65535), np.clip(nd[r, c] * 255, 0, 255)].round().astype('u2'); np.save(O / f'trees_{x}_{y}.npy', o); log.append(dict(x=x, y=y, points=int(np_), trees=len(o), tall=round(float(hh.max()), 1) if len(o) else 0, lidar=[p[2] for p in pr]))
    print('=', log[-1], round(time.time() - t0), 's', flush=True)
json.dump(log, open(O / f'trees_log_{k}.json', 'w'))
