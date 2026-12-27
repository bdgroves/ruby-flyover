"""Heights and photos for the crest, on GitHub Actions.
  core k      one of 5 strips, 10 km tall: heights and NAIP photo at 2 m
  near k n    the 2 km tiles by the trail and in the canyon, at 1 m: heights and NAIP
  wide        the basins around: heights at 40 m, Sentinel-2 summer picture
  seasons     Sentinel-2 over the core in summer, aspen time and winter, 10 m
Heights are uint16: metres = value * scale + offset (in the tags)."""
import json, sys, os, time
from pathlib import Path
import numpy as np, rasterio, requests
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds, reproject
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='6', GDAL_HTTP_RETRY_DELAY='3', VSI_CACHE='TRUE', GDAL_CACHEMAX='1500', AWS_NO_SIGN_REQUEST='YES')
H = {'User-Agent': 'map-data-fetch/1.0'}
O = Path('out'); O.mkdir(exist_ok=True)
Image.MAX_IMAGE_PIXELS = None


def dem_list(box):
    w, s, e, n = transform_bounds(C.CRS, 'EPSG:4326', *box)
    for k in range(8):
        try:
            r = requests.get('https://tnmaccess.nationalmap.gov/api/v1/products', headers=H, timeout=120, params={'datasets': 'Digital Elevation Model (DEM) 1 meter', 'bbox': f'{w},{s},{e},{n}', 'max': 200, 'outputFormat': 'JSON'}); it = r.json()['items']; break
        except Exception as ex: print('tnm', ex, flush=True); time.sleep(15 * (k + 1))
    rank = lambda t: 0 if 'EastCentral' in t else 1 if 'USFSR4' in t else 2
    return sorted(((rank(i['title']), i['title'], i['downloadURL']) for i in it))


def heights(box, res):
    l, b, r, t = box; w, h = int((r - l) / res), int((t - b) / res); T = from_origin(l, t, res, res); z = np.full((h, w), np.nan, 'f4'); used = {}
    for rank, title, url in dem_list(box):
        if np.isfinite(z).all(): break
        for k in range(4):
            try:
                a = np.full((h, w), np.nan, 'f4')
                with rasterio.open('/vsicurl/' + url) as s: reproject(rasterio.band(s, 1), a, dst_transform=T, dst_crs=C.CRS, dst_nodata=np.nan, resampling=Resampling.average if res > 1 else Resampling.bilinear, num_threads=2)
                break
            except Exception as ex: print('retry', title, ex, flush=True); time.sleep(8)
        a[(a < 1000) | (a > 4500)] = np.nan; have = np.isfinite(z); both = have & np.isfinite(a); new = ~have & np.isfinite(a)
        if not new.any(): continue
        d = float(np.median(z[both] - a[both])) if rank and both.sum() > 2000 else 0.; z[new] = a[new] + d; used[title] = [int(new.sum()), round(d, 3)]
    print('=', box, 'covered', round(float(np.isfinite(z).mean()), 5), used, flush=True); return z, T, used


def save_h(z, T, name, scale, used):
    off = float(np.floor(np.nanmin(z))); v = np.where(np.isfinite(z), np.clip(np.round((z - off) / scale), 0, 65534), 65535).astype('u2')
    with rasterio.open(O / f'{name}.tif', 'w', driver='GTiff', width=z.shape[1], height=z.shape[0], count=1, dtype='uint16', crs=C.CRS, transform=T, nodata=65535, compress='deflate', predictor=2, zlevel=9, tiled=True) as d: d.write(v, 1); d.update_tags(scale=str(scale), offset=str(off), used=json.dumps(used))
    print('  ', name, (O / f'{name}.tif').stat().st_size // 1000000, 'MB', flush=True)


def pc():
    import planetary_computer, pystac_client
    return pystac_client.Client.open('https://planetarycomputer.microsoft.com/api/stac/v1', modifier=planetary_computer.sign_inplace)


def naip(box, res, name, nir=True):
    l, b, r, t = box; w, h = int((r - l) / res), int((t - b) / res); T = from_origin(l, t, res, res); out = np.zeros((4, h, w), 'u1'); have = np.zeros((h, w), bool); yrs = set()
    for k in range(5):
        try: it = sorted(pc().search(collections=['naip'], bbox=transform_bounds(C.CRS, 'EPSG:4326', *box)).items(), key=lambda i: i.datetime, reverse=True); break
        except Exception as ex: print('pc', ex, flush=True); time.sleep(20)
    for i in it:
        if have.mean() > .9999: break
        for k in range(4):
            try:
                a = np.zeros((4, h, w), 'u1')
                with rasterio.open(i.assets['image'].href, **({'overview_level': 0} if res >= 1.2 else {})) as s:
                    if s.count < 4: raise RuntimeError('bands')
                    reproject(rasterio.band(s, [1, 2, 3, 4]), a, dst_transform=T, dst_crs=C.CRS, resampling=Resampling.average, dst_nodata=0, num_threads=2)
                break
            except Exception as ex: print('retry naip', ex, flush=True); time.sleep(6)
        new = (a[:3].max(0) > 0) & ~have
        if new.any(): out[:, new] = a[:, new]; have |= new; yrs.add(str(i.datetime.date()))
    Image.fromarray(np.moveaxis(out[:3], 0, -1)).save(O / f'{name}.jpg', quality=92, subsampling=0)
    if nir: Image.fromarray(out[3]).resize((w // 2, h // 2), Image.BOX).save(O / f'{name}_nir.jpg', quality=88)
    print('= naip', name, sorted(yrs), round(float(have.mean()), 5), flush=True)


def core(k):
    l, b, r, t = C.CORE; hh = (t - b) // C.STRIPS; box = (l, t - hh * (k + 1), r, t - hh * k); z, T, u = heights(box, 2.); save_h(z, T, f'core{k}_h', .03, u); naip(box, 2., f'core{k}_c')


def near(k, n):
    for j, (x, y) in enumerate(C.corridor()):
        if j % n != k: continue
        box = (x, y, x + 2000, y + 2000); z, T, u = heights(box, 1.); save_h(z, T, f'n_{x}_{y}_h', .02, u); naip(box, 1., f'n_{x}_{y}_c')


def s2(box, res, window, name, bands, best=1, cc=8, years=range(2018, 2027), ov=None):
    """clearest Sentinel-2 day in a window (month-day range), over years; reflectance as 8-bit sqrt"""
    l, b, r, t = box; w, h = int((r - l) / res), int((t - b) / res); T = from_origin(l, t, res, res); ll = transform_bounds(C.CRS, 'EPSG:4326', *box); cat = pc(); days = {}
    for y in years:
        try: its = list(cat.search(collections=['sentinel-2-l2a'], bbox=ll, datetime=f'{y}-{window[0]}/{y}-{window[1]}', query={'eo:cloud_cover': {'lt': cc}}).items())
        except Exception as ex: print('s2', y, ex, flush=True); continue
        for i in its: days.setdefault(str(i.datetime.date()), []).append(i)
    from shapely.geometry import box as B, shape
    from shapely.ops import unary_union
    A = B(*ll); sc = []
    for d, its in days.items():
        cov = unary_union([shape(i.geometry) for i in its]).intersection(A).area / A.area; cl = np.mean([i.properties['eo:cloud_cover'] for i in its]); sc.append((round(cov, 3), round(float(cl), 2), d))
    sc.sort(key=lambda q: (-(q[0] > .985), q[1])); print('=', name, sc[:10], flush=True)
    for m, (cov, cl, d) in enumerate(sc[:best]):
        out = np.zeros((len(bands), h, w), 'f4'); have = np.zeros((h, w), bool)
        for i in sorted(days[d], key=lambda i: i.properties['eo:cloud_cover']):
            a = np.zeros((len(bands), h, w), 'f4')
            for q, bd in enumerate(bands):
                with rasterio.open(i.assets[bd].href, **({} if ov is None else {'overview_level': ov - (bd == 'B11')})) as s: reproject(rasterio.band(s, 1), a[q], dst_transform=T, dst_crs=C.CRS, resampling=Resampling.average if res > 10 else Resampling.bilinear, src_nodata=0, dst_nodata=0, num_threads=2)
            if float(i.properties.get('s2:processing_baseline', '0') or 0) >= 4: a = np.where(a > 0, np.maximum(a - 1000, 1), 0)
            new = (a.min(0) > 0) & ~have; out[:, new] = a[:, new]; have |= new
        v = np.clip(np.sqrt(np.clip(out / 10000 / 1.2, 0, 1)) * 255, 0, 255).astype('u1'); nm = f'{name}_{m}'
        with rasterio.open(O / f'{nm}.tif', 'w', driver='GTiff', width=w, height=h, count=len(bands), dtype='uint8', crs=C.CRS, transform=T, compress='deflate', predictor=2, zlevel=9, tiled=True) as f: f.write(v); f.update_tags(date=d, bands=','.join(bands), cloud=str(cl))
        print('  ', nm, d, 'have', round(float(have.mean()), 4), (O / f'{nm}.tif').stat().st_size // 1000000, 'MB', flush=True)


def wide():
    l, b, r, t = C.WIDE; res = 40.; w, h = int((r - l) / res), int((t - b) / res); T = from_origin(l, t, res, res); z = np.full((h, w), np.nan, 'f4'); W, S, E, N = transform_bounds(C.CRS, 'EPSG:4326', *C.WIDE)
    for n in range(int(np.floor(S)) + 1, int(np.floor(N)) + 2):
        for m in range(int(np.floor(-E)) + 1, int(np.floor(-W)) + 2):
            u = f'https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/n{n:02d}w{m:03d}/USGS_1_n{n:02d}w{m:03d}.tif'
            try:
                a = np.full((h, w), np.nan, 'f4')
                with rasterio.open('/vsicurl/' + u) as s: reproject(rasterio.band(s, 1), a, dst_transform=T, dst_crs=C.CRS, dst_nodata=np.nan, resampling=Resampling.average)
                a[(a < 500) | (a > 4500)] = np.nan; z = np.where(np.isfinite(z), z, a)
            except Exception as ex: print('wide', u, ex, flush=True)
    print('= wide', np.isfinite(z).mean(), np.nanmin(z), np.nanmax(z), flush=True); save_h(z, T, 'wide_h', .05, {})
    s2(C.WIDE, res, ('07-10', '08-25'), 'wide_summer', ['B04', 'B03', 'B02'], best=2, cc=3)


def late():
    six = ['B04', 'B03', 'B02', 'B08', 'B11']
    s2(C.CORE, 10., ('10-09', '10-19'), 'gold', six, best=3, cc=4)
    s2(C.WIDE, 40., ('02-17', '02-17'), 'wide_winter', six, cc=60, years=[2022], ov=1); s2(C.WIDE, 40., ('10-14', '10-14'), 'wide_gold', six, cc=60, years=[2024], ov=1)


def seasons():
    six = ['B04', 'B03', 'B02', 'B08', 'B11']
    s2(C.CORE, 10., ('07-20', '08-20'), 'summer', six, best=1, cc=3); s2(C.CORE, 10., ('09-24', '10-14'), 'fall', six, best=3, cc=6); s2(C.CORE, 10., ('02-01', '03-20'), 'winter', six, best=2, cc=6)


a = sys.argv; {'core': lambda: core(int(a[2])), 'near': lambda: near(int(a[2]), int(a[3])), 'wide': wide, 'seasons': seasons, 'late': late}[a[1]]()
