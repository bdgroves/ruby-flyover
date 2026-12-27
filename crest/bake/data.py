"""data.json: trail on the lidar, lakes, names, runners' pace, stars, tile lists."""
from lib import *
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
import rasterio.features as rf
H = core2(); wz, wt = load(G + 'wide_h.tif'); wz = fillnan(wz)
def near(x, y, box, m=0):                       # 1 m heights in a box, from the close tiles where they exist, else 2 m
    x0, y0, x1, y1 = box; w, h = int(x1 - x0), int(y1 - y0); c0, r0 = int((x0 - L) / 2), int((T - y1) / 2); out = cv2.resize(np.asarray(H[r0:r0 + h // 2 + 1, c0:c0 + w // 2 + 1]).astype('f4'), (w, h), interpolation=cv2.INTER_LINEAR)
    for X in range(int(x0 // 2000 * 2000), int(x1) + 1, 2000):
        for Y in range(int(y0 // 2000 * 2000), int(y1) + 1, 2000):
            p = G + f'n_{X}_{Y}_h.tif'
            if not os.path.exists(p): continue
            z = fillnan(load(p)[0]); a0, a1 = max(0, X - x0), min(w, X + 2000 - x0); b0, b1 = max(0, y1 - Y - 2000), min(h, y1 - Y)
            if a1 > a0 and b1 > b0: out[int(b0):int(b1), int(a0):int(a1)] = z[int(b0 - (y1 - Y - 2000)):int(b1 - (y1 - Y - 2000)), int(a0 + x0 - X):int(a1 + x0 - X)]
    return out
def zat(x, y): j, i = (T - y) / 2 - .5, (x - L) / 2 - .5; i = np.clip(i, 0, H.shape[1] - 1.01); j = np.clip(j, 0, H.shape[0] - 1.01); a, b = int(j), int(i); f, g = j - a, i - b; q = np.asarray(H[a:a + 2, b:b + 2]).astype(float); return float((q[0, 0] * (1 - g) + q[0, 1] * g) * (1 - f) + (q[1, 0] * (1 - g) + q[1, 1] * g) * f)
P = C.TRAIL; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; ST = 20.; q = np.arange(0, s[-1] + ST, ST).clip(0, s[-1]); X, Y = np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1]); Z = np.array([zat(a, b) for a, b in zip(X, Y)]); Zs = ndi.gaussian_filter1d(Z, 1.2); mi = q / 1609.344
gain = np.diff(ndi.gaussian_filter1d(Z, 2.5)); print('miles', mi[-1], 'start', Z[0] / .3048, 'end', Z[-1] / .3048, 'max', Z.max() / .3048, 'at', mi[Z.argmax()], 'gain', gain[gain > 0].sum() / .3048, 'loss', gain[gain < 0].sum() / .3048, 'above 10k ft mi', (Z > 3048).mean() * mi[-1])
for a, b in ((15, 17.2), (17, 28.7), (32.7, 34.2)): m = (mi >= a) & (mi <= b); print('high in', a, b, round(Z[m].max() / .3048), 'at', round(mi[m][Z[m].argmax()], 2), 'low', round(Z[m].min() / .3048), 'share over 10k', round(float((Z[m] > 3048).mean()), 2))
# pace: grade-weighted between the splits Cole Campbell wrote down
gr = np.gradient(ndi.gaussian_filter1d(Z, 3), ST); cost = 1 + 4.2 * np.clip(gr, 0, .6) + 1.1 * np.clip(-gr - .10, 0, 1) * 3 - .9 * np.clip(-gr, 0, .10); cc = np.r_[0, np.cumsum((cost[1:] + cost[:-1]) / 2)]
AN = [(0, 0), (6.0, 53 * 60), (11.24, 103 * 60), (11.25, 104 * 60), (16.92, 170 * 60), (16.93, 177 * 60), (27.47, 290 * 60), (33.27, 347 * 60), (mi[-1], 22342)]; t = np.zeros(len(q))
for (a, ta), (b, tb) in zip(AN[:-1], AN[1:]):
    m = (mi >= a - 1e-9) & (mi <= b + 1e-9); ca, cb = np.interp(a, mi, cc), np.interp(b, mi, cc); t[m] = ta + (tb - ta) * (cc[m] - ca) / max(cb - ca, 1e-9)
t = np.maximum.accumulate(t); pace = (t / t[-1]).round(6).tolist(); print('Overland arrive', np.interp(16.9, mi, t) / 60, 'Wines', np.interp(27.47, mi, t) / 60)
# lakes: grown on the flat water the lidar crews leveled
W_ = json.load(open(V + 'osm_water.json'))['elements']; lakes = []; names = []
def ring(e): g = e.get('geometry') or max((m['geometry'] for m in e['members'] if m.get('role') == 'outer' and m.get('geometry')), key=len); return [UT.transform(p['lon'], p['lat']) for p in g]
for e in W_:
    tg = e.get('tags', {})
    if tg.get('natural') != 'water': continue
    r = ring(e)
    if len(r) < 4: continue
    p = Polygon(r).buffer(0)
    if p.is_empty or p.area < 700: continue
    c = p.centroid
    if not (L + 200 < c.x < R - 200 and B + 200 < c.y < T - 200) or zat(c.x, c.y) < 2350: continue
    x0, y0, x1, y1 = [int(v) for v in p.buffer(60).bounds]; z = near(0, 0, (x0, y0, x1, y1)); tr = rasterio.transform.from_origin(x0, y1, 1, 1); m = rf.rasterize([p], z.shape, transform=tr) > 0
    if m.sum() < 300 or tg.get('name') == 'Cottonwood Basin': continue
    lv = float(np.median(z[m])); flat = np.abs(z - lv) < .22; lab, n = ndi.label(ndi.binary_opening(flat, iterations=2)); ids = np.bincount(lab[m].ravel()); ids[0] = 0; best = ids.argmax(); w = ndi.binary_fill_holes(lab == best); ok = ids[best] > .35 * m.sum() and w.sum() < 3 * m.sum(); w = ndi.binary_dilation(w, iterations=2) if ok else m
    sh = max((Polygon(g['coordinates'][0]) for g, v in rf.shapes(w.astype('u1'), transform=tr) if v), key=lambda a: a.area); sh = sh.simplify(1.6); cx = [[round((a - OX) / 1000, 4), round(-(b - OY) / 1000, 4)] for a, b in sh.exterior.coords[:-1]]; nm = tg.get('name', ''); lakes.append(dict(n=nm, y=round((lv + .25) / 1000, 5), r=cx)); print('lake', nm, 'level', round(lv, 2), 'm', round(lv / .3048), 'ft', 'lidar' if ok else 'map', round(sh.area / 4046.86, 1), 'acres')
    if nm and nm not in [n['n'] for n in names]: k = sh.representative_point(); names.append(dict(n=nm, k='lake', x=round((k.x - OX) / 1000, 3), z=round(-(k.y - OY) / 1000, 3), y=round(lv / 1000, 4), f=5))
top = {}
for nm, la, lo, far in [('Green Mountain', 40.39548, -115.50672, 9), ('Tipton Peak', 40.42298, -115.47922, 9), ('King Peak', 40.4766, -115.47061, 10), ('Wines Peak', 40.54854, -115.40477, 10), ('Lake Peak', 40.56357, -115.3951, 7), ('Liberty Peak', 40.58652, -115.40008, 6), ('Snow Lake Peak', 40.60527, -115.39675, 9), ('Mount Fitzgerald', 40.60499, -115.41009, 9), ('Ruby Dome', 40.62168, -115.47540, 16), ('Mount Silliman', 40.61882, -115.45645, 10), ('Verdi Peak', 40.64437, -115.35783, 9), ('Mount Gilbert', 40.62437, -115.44617, 9)]:
    x, y = UT.transform(lo, la); z = near(0, 0, (int(x) - 220, int(y) - 220, int(x) + 220, int(y) + 220)); a, b = np.unravel_index(z.argmax(), z.shape); top[nm] = float(z.max()); X_, Y_ = int(x) - 220 + b, int(y) + 220 - a; names.append(dict(n=nm, x=round((X_ - OX) / 1000, 3), z=round(-(Y_ - OY) / 1000, 3), y=round(top[nm] / 1000, 4), f=far)); print('peak', nm, round(top[nm], 1), 'm', round(top[nm] / .3048), 'ft', 'moved', round(float(np.hypot(X_ - x, Y_ - y))), 'm')
for nm, la, lo in [('Liberty Pass', 40.5867, -115.39375), ('Roads End', 40.60376, -115.37591), ('Harrison Pass', 40.3255, -115.51049)]: x, y = UT.transform(lo, la); names.append(dict(n=nm, x=round((x - OX) / 1000, 3), z=round(-(y - OY) / 1000, 3), y=round(zat(x, y) / 1000, 4), f=5))
wzat = lambda x, y: float(wz[int((C.WIDE[3] - y) / 40), int((x - C.WIDE[0]) / 40)])
for nm, la, lo in [('Elko', 40.8324, -115.7631), ('Spring Creek', 40.7266, -115.5859), ('Lamoille', 40.7277, -115.4781), ('Jiggs', 40.4252, -115.6659), ('Ruby Valley', 40.4938, -115.3289)]: x, y = UT.transform(lo, la); names.append(dict(n=nm, k='town', x=round((x - OX) / 1000, 3), z=round(-(y - OY) / 1000, 3), y=round(wzat(x, y) / 1000, 4)))
st = [[round(f['geometry']['coordinates'][0], 2), round(f['geometry']['coordinates'][1], 2), f['properties']['mag'], round(float(f['properties']['bv'] or .5), 2)] for f in json.load(open('/home/claude/rc/sky/package/data/stars.6.json'))['features'] if f['properties']['mag'] < 6.01 and f['geometry']['coordinates'][1] > -52]
st += [[72.898, 21.81, -2.1, .8], [65.95, 21.01, .9, 1.5], [350.0, -6.6, .8, .9]]      # Jupiter, Mars and Saturn, 5:33 am, August 1, 2024
areas = json.load(open(W + 'areas.json')); fine = json.load(open(W + 'fine.json')); x0 = min(f[1] for f in fine); z0 = min(f[2] for f in fine); nx = int(round((max(f[1] for f in fine) - x0) / 2)) + 1; nz = int(round((max(f[2] for f in fine) - z0) / 2)) + 1
D = dict(areas=areas, core=[(L - OX) / 1000, -(T - OY) / 1000, (R - L) / 1000, (T - B) / 1000], fine=fine, fineN=501, mask=dict(x0=x0, z0=z0, nx=nx, nz=nz, s=2), trailStep=ST / 1000, len=round(float(s[-1]) / 1000, 4), trail=[[round((a - OX) / 1000, 4), round(-(b - OY) / 1000, 4), round(float(c), 1)] for a, b, c in zip(X, Y, Zs)], paceStep=ST / 1000, pace=pace, lakes=lakes, names=names, stars=st,
    towns=[[-115.7631, 40.8324, 420, 3.6], [-115.5859, 40.7266, 260, 5.5], [-115.4781, 40.7277, 46, 1.4], [-115.6659, 40.4252, 7, 1.0], [-115.3289, 40.4938, 14, 5.0], [-115.45, 40.21, 5, 1.2]],
    runners=[dict(n='Cole Campbell', w='Fastest known time, August 1, 2024', t=22342, c=[1., .70, .36]), dict(n='Anna Fisher', w='Women’s record, August 1, 2025', t=30077, c=[.98, .45, .62]), dict(n='A backpacker', w='Two miles an hour, with breaks', t=1e9, kmh=3.219, c=[.55, .84, 1.])],
    facts=dict(liberty=next(l['y'] for l in lakes if l['n'] == 'Liberty Lake') * 1000 / .3048, overland=next(l['y'] for l in lakes if l['n'] == 'Overland Lake') * 1000 / .3048, wines=float(Z.max()) / .3048, dome=top['Ruby Dome'] / .3048), ice=json.load(open(W + 'ice.json')) if os.path.exists(W + 'ice.json') else None, sea=json.load(open(W + 'sea.json')) if os.path.exists(W + 'sea.json') else None)
json.dump(D, open(SITE + 'data.json', 'w'), separators=(',', ':'), ensure_ascii=False); print('data.json', os.path.getsize(SITE + 'data.json') // 1000, 'KB', len(st), 'stars', len(lakes), 'lakes')
