"""500 m squares at half a meter: ground from the lidar points themselves, and the full aerial photo with its own shadows taken back out."""
from lib import *
import math
Q = '/home/claude/rc/q/'; os.makedirs(SITE + 'q', exist_ok=True); M = 16; N = 1033; HM = 32                    # source has an 8 m margin (16 cells each side), 1032 cells
SHOW = '--show' in sys.argv; only = [a for a in sys.argv[1:] if not a.startswith('--')]
D = json.load(open(SITE + 'data.json')); LK = [(l, np.array([[OX + p[0] * 1000, OY - p[1] * 1000] for p in l['r']])) for l in D['lakes']]
def tif(p): s = rasterio.open(p); v = s.read(1).astype('f4'); z = v / 100 + float(s.tags()['offset']); z[v == 65535] = np.nan; return z
def dem1(x, y):                                  # the published 1 m model over the same frame, to fill gaps under thick trees
    X0, Y1 = x - 8, y + 508; out = np.full((1032, 1032), np.nan, 'f4')
    H = core2(); c0, r0 = (X0 - L) / 2 - .5, (T - Y1) / 2 - .5; u = np.arange(1032) * .25 + .125; XX, YY = np.meshgrid(u + c0, u + r0); a = np.asarray(H[max(0, int(r0) - 2):int(r0) + 264, max(0, int(c0) - 2):int(c0) + 264]).astype('f4'); out = cv2.remap(a, (XX - max(0, int(c0) - 2)).astype('f4'), (YY - max(0, int(r0) - 2)).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    for tx in {X0 // 2000 * 2000, (X0 + 515) // 2000 * 2000}:
        for ty in {(Y1 - 516) // 2000 * 2000, (Y1 - 1) // 2000 * 2000}:
            p = G + f'n_{tx}_{ty}_h.tif'
            if not os.path.exists(p): continue
            z = fillnan(load(p)[0]); v = np.arange(1032) * .5 + .25; cx, cy = X0 + v - tx - .5, (ty + 2000) - (Y1 - v) - .5; mx, my = np.meshgrid(cx.astype('f4'), cy.astype('f4')); ok = (mx > -.6) & (my > -.6) & (mx < 1999.6) & (my < 1999.6); r = cv2.remap(z, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); out[ok] = r[ok]
    return out
def fast(z, r, e):                               # edge-keeping smoothing: takes out lidar speckle, keeps ledges and blocks
    k = (2 * r + 1, 2 * r + 1); b = lambda a: cv2.blur(a, k); m = b(z); v = b(z * z) - m * m; a = v / (v + e * e); return b(a) * z + b(m - a * m)
def shadow(z, az, el, step=.5):                  # what the sun could reach when the photo was taken
    t = math.tan(math.radians(el)); dx, dy = math.sin(math.radians(az)), -math.cos(math.radians(az)); h = z.copy(); out = np.zeros(z.shape, 'f4'); w = h.shape[1]; d = 1.
    while d < 90:
        A = np.float32([[1, 0, dx * d], [0, 1, dy * d]]); s = cv2.warpAffine(z, A, (w, w), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) - d * step * t; out = np.maximum(out, s - z); d *= 1.13; d += .6
    return 1 - np.clip(out / .8, 0, 1)
def fit_sun(items, day):                         # the photo's sun: walk its path that day, keep the hour whose hillshade explains the brightness best
    n = (np.datetime64(day) - np.datetime64(day[:4] + '-01-01')).astype(int); dc = math.radians(-23.44 * math.cos(2 * math.pi * (n + 10) / 365)); la = math.radians(40.5); best = (-9, 0, 0)
    for H in np.arange(-65, 66, 2.5):
        h = math.radians(H); el = math.asin(math.sin(la) * math.sin(dc) + math.cos(la) * math.cos(dc) * math.cos(h)); az = math.atan2(-math.cos(dc) * math.sin(h), math.sin(dc) * math.cos(la) - math.cos(dc) * math.sin(la) * math.cos(h)); c = []
        for l, nx, ny, nz, m in items: q = np.clip(nx * math.sin(az) * math.cos(el) + ny * math.cos(az) * math.cos(el) + nz * math.sin(el), 0, 1); c.append(np.corrcoef(q[m], l[m])[0, 1])
        best = max(best, (float(np.mean(c)), round(math.degrees(az) % 360, 1), round(math.degrees(el), 1)))
    return best
def normals(z): g = cv2.GaussianBlur(z, (0, 0), 1.); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8 / .5; gy = -cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8 / .5; q = 1 / np.sqrt(1 + gx * gx + gy * gy); return -gx * q, -gy * q, q
def ground(x, y):
    g, d = tif(Q + f'q_{x}_{y}_g.tif'), tif(Q + f'q_{x}_{y}_d.tif'); b = dem1(x, y); m = np.isfinite(g); off = float(np.median((g - b)[m])) if m.mean() > .05 else 0; r = np.where(m, g - b - off, 0); r = np.clip(r, -6, 6)
    # gaps: ease from the points into the 1 m model
    w = cv2.GaussianBlur(m.astype('f4'), (0, 0), 2.); fill = cv2.GaussianBlur(r * m, (0, 0), 2.) / np.maximum(w, .02) * np.clip(w * 3, 0, 1); z = b + np.where(m, r, fill)
    c = cv2.imread(Q + f'q_{x}_{y}_c.jpg')[..., ::-1]; ni = cv2.imread(Q + f'q_{x}_{y}_nir.jpg', 0).astype('f4'); nd = cv2.blur((ni - c[..., 0]) / (ni + c[..., 0] + 1.), (5, 5))
    # boulders and blocks the lidar crew's software dropped from "ground": put back where nothing green grows
    dd = np.where(np.isfinite(d), d - off, z); gx = cv2.Sobel(cv2.GaussianBlur(z, (0, 0), 1.5), cv2.CV_32F, 1, 0, ksize=3) / 4; gy = cv2.Sobel(cv2.GaussianBlur(z, (0, 0), 1.5), cv2.CV_32F, 0, 1, ksize=3) / 4; sl = np.hypot(gx, gy); e = dd - z - .45 * sl - .06; rock = ((e > .28) & (e < 5) & (nd < .10)).astype('u1'); rock = cv2.morphologyEx(rock, cv2.MORPH_OPEN, np.ones((2, 2), 'u1')); q = cv2.GaussianBlur(rock.astype('f4'), (0, 0), .7); z = z + np.clip(e, 0, 5) * np.clip(q * 1.6, 0, 1) * (rock > 0)
    return z, dd, c, nd, float(rock.mean()), float(m.mean())
def lakes(z, x, y):                              # under the water: a bed that falls away from shore
    for l, P in LK:
        if P[:, 0].max() < x - 12 or P[:, 0].min() > x + 512 or P[:, 1].max() < y - 12 or P[:, 1].min() > y + 512: continue
        pad = 200; s = z.shape[0] + 2 * pad; im = np.zeros((s, s), 'u1'); pt = np.c_[(P[:, 0] - (x - 8)) / .5 + pad, ((y + 508) - P[:, 1]) / .5 + pad]; cv2.fillPoly(im, [np.round(pt * 16).astype('i4')], 1, shift=4); sd = cv2.distanceTransform(im, cv2.DIST_L2, 5)[pad:-pad, pad:-pad] * .5; lv = l['y'] * 1000; z = np.where(sd > 0, np.minimum(z, lv - .08 - np.minimum(sd * .30, 14)), z)
    return z
def suns_(x, y): q = json.load(open(W + 'suns.json')); return (117.5, 26.6) if (x, y) in SEP else tuple(q['2024-08-15'][1:])
SEP = {(r['x'], r['y']) for f in __import__('glob').glob(Q + 'close_log_*.json') for r in json.load(open(f)) if r['photo'] and r['photo'][0][0][:10] == '2024-09-24'}
def shrubs(z, dd, c, nd, x, y, nm):              # sagebrush, willow and small pines too low for the tree list: dark spots in the photo, stood up where they are
    l = ((c.astype('f4') / 255) ** 2.2) @ np.array([.3, .59, .11], 'f4'); r = cv2.GaussianBlur(l, (0, 0), 1.1) / np.maximum(cv2.GaussianBlur(l, (0, 0), 6.), .01); ch = np.clip(cv2.GaussianBlur(dd - z, (0, 0), .8), 0, 9); sn = suns_(x, y); tall = cv2.dilate(((dd - z > 2.0) | ((shadow(np.maximum(z, np.where(nd > .02, dd, z)), *sn) < .6) & (shadow(z, *sn) > .7))).astype('u1'), np.ones((7, 7), 'u1')) > 0
    gx = cv2.Sobel(cv2.GaussianBlur(z, (0, 0), 1.5), cv2.CV_32F, 1, 0, ksize=3) / 4; gy = cv2.Sobel(cv2.GaussianBlur(z, (0, 0), 1.5), cv2.CV_32F, 0, 1, ksize=3) / 4; sl = np.hypot(gx, gy); wet = np.zeros(z.shape, 'u1')
    for la, P in LK: cv2.fillPoly(wet, [np.round(np.c_[(P[:, 0] - (x - 8)) / .5, ((y + 508) - P[:, 1]) / .5]).astype('i4')], 1)
    sc = np.clip((.90 - r) * 3, 0, 1) * np.clip((nd + .02) * 9, 0, 1) + np.clip(ch - .45, 0, 1) * np.clip((nd - .10) * 6, 0, 1) * .8; sc[tall | (sl > .8) | (cv2.dilate(wet, np.ones((5, 5), 'u1')) > 0)] = 0; sc += np.random.default_rng(x + y).random(sc.shape).astype('f4') * .02 * (sc > 0); top = (sc > .10) & (sc >= cv2.dilate(sc, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))); top[:M] = top[-M:] = False; top[:, :M] = top[:, -M:] = False; j, i = np.nonzero(top); w = sc[j, i]
    if len(w) > CAP: k = np.argsort(-w)[:CAP]; j, i, w = j[k], i[k], w[k]
    rng = np.random.default_rng(x * 3 + y); o = rng.permutation(len(w)); j, i, w = j[o], i[o], w[o]; h = np.clip(np.maximum(ch[j, i] * 1.05, .34 + .5 * w) * (.8 + .45 * rng.random(len(w))), .3, 2.1); zz = cv2.GaussianBlur(z, (0, 0), 1.)[j, i]; col = cv2.GaussianBlur(c, (0, 0), 1.)[j, i].astype('f4'); lum = col.mean(1); col = col * np.clip(74 / np.maximum(lum, 14), .6, 2.2)[:, None]; col[:, 2] = np.minimum(col[:, 2], col[:, 1] * .92); col[:, 0] = np.minimum(col[:, 0], col[:, 1] * 1.12); col = np.clip(col, 0, 255); R_, G_, B_ = col.astype('u2').T
    rec = np.zeros(len(w), dtype=[('x', '<u2'), ('z', '<u2'), ('y', '<u2'), ('h', 'u1'), ('v', 'u1'), ('c', '<u2'), ('r', 'u1'), ('w', 'u1')]); rec['x'] = (i - M + rng.random(len(w))) / 1000 * 65535; rec['z'] = (j - M + rng.random(len(w))) / 1000 * 65535; rec['y'] = np.clip((zz - 1500) / .04, 0, 65535); rec['h'] = np.clip(h * 100, 0, 255); rec['v'] = np.where((nd[j, i] < .30) | (rng.random(len(w)) < .85), 5, 3); rec['c'] = ((R_ >> 3) << 11) | ((G_ >> 2) << 5) | (B_ >> 3); rec['r'] = rng.integers(0, 256, len(w)); rec['w'] = rng.integers(0, 256, len(w)); rec.tofile(SITE + f'q/{nm}-b.bin'); return len(w)
if __name__ == '__main__' and '--shrubs' in sys.argv:
    n = 0; T9 = json.load(open('/home/claude/ruby-flyover/crest/close_tiles.json'))
    for t in T9:
        x, y = t[:2]; CAP = 7000 if t[2] < .72 or t[3] == 'lake' else 3200; nm = f'{(x - 600000) // 100:03d}_{(y - 4400000) // 100:04d}'
        if only and nm not in only: continue
        z, dd, c, nd, rk, cov = ground(x, y); z = fast(z, 2, .055); k = shrubs(z, dd, c, nd, x, y, nm); n += k; print(nm, k, flush=True)
    print('shrubs', n)
elif __name__ == '__main__':
    T9 = json.load(open('/home/claude/ruby-flyover/crest/close_tiles.json')); T9 = [t for t in T9 if os.path.exists(Q + f'q_{t[0]}_{t[1]}_g.tif')]; logs = {}
    for f in __import__('glob').glob(Q + 'close_log_*.json'):
        for r in json.load(open(f)): logs[(r['x'], r['y'])] = r
    keep = T9; print(len(T9), 'squares fetched,', len(keep), 'kept'); day = lambda t: logs[(t[0], t[1])]['photo'][0][0][:10] if (t[0], t[1]) in logs and logs[(t[0], t[1])]['photo'] else '?'
    from collections import defaultdict; grp = defaultdict(list); [grp[day(t)].append(t) for t in T9]; suns = {}; rng = np.random.default_rng(4); sp = W + 'suns.json'
    if os.path.exists(sp): suns = json.load(open(sp))
    for k, v in grp.items():
        if k in suns: continue
        it = []
        for t in [v[i] for i in rng.permutation(len(v))[:14]]:
            z, dd, c, nd, _, _ = ground(t[0], t[1]); z = rs(z, 258, 258); nx, ny, nz = normals(cv2.GaussianBlur(z, (0, 0), 1.) / 4.); l = rs(((c / 255.) ** 2.2).astype('f4') @ np.array([.3, .59, .11], 'f4'), 258, 258); m = (rs(nd, 258, 258) < .12) & (l > .02)
            if m.mean() > .1: it.append((l, nx, ny, nz, m))
        suns[k] = fit_sun(it, k) if it else (0, 170, 60); print('photo of', k, len(v), 'squares, sun fits', suns[k], flush=True)
    json.dump(suns, open(sp, 'w')); out = []; tot = [0, 0]
    for t in keep:
        x, y = t[0], t[1]; nm = f'{(x - 600000) // 100:03d}_{(y - 4400000) // 100:04d}'
        if only and nm not in only: continue
        z, dd, c, nd, rk, cov = ground(x, y); z = fast(z, 2, .055); z = lakes(z, x, y); r, az, el = suns[day(t)]
        lin = (c.astype('f4') / 255) ** 2.2; nx, ny, nz = normals(z); a_, e_ = math.radians(az), math.radians(el); ndl = np.clip(nx * math.sin(a_) * math.cos(e_) + ny * math.cos(a_) * math.cos(e_) + nz * math.sin(e_), 0, 1); surf = np.maximum(z, np.where(nd > .08, dd, z)); sh = shadow(surf, az, el); lit = cv2.GaussianBlur(ndl * sh, (0, 0), 1.8); flat = math.sin(e_)
        k = (.26 + .74 * flat) / (.26 * (.5 + .5 * nz) + .74 * lit); k = 1 + (np.clip(k, .74, 2.) - 1) * .62; lin = lin * np.stack([k, k, k ** .93], -1)                     # shade back up, less so in blue: skylight already filled it
        # trees now stand in 3D with live shadows, so take the photographed crowns and their shadows off the ground: fill from open ground close by, keep the grain
        crown = (dd - z > 2.) & (nd > .02); tsh = (sh < .6) & (shadow(z, az, el) > .7); cm = cv2.dilate((crown | tsh).astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype('f4'); fr = 1 - cm; lum = lin @ np.array([.3, .59, .11], 'f4'); fill, got = np.zeros_like(lin), np.zeros(z.shape, 'f4')
        for sg in (3., 7., 16.):
            wq = cv2.GaussianBlur(fr, (0, 0), sg); q = cv2.GaussianBlur(lin * fr[..., None], (0, 0), sg) / np.maximum(wq, 1e-3)[..., None]; a_w = np.clip((wq - .06) * 6, 0, 1) * (1 - got); fill += q * a_w[..., None]; got += a_w
        grain = np.clip(lum / np.maximum(cv2.GaussianBlur(lum, (0, 0), 2.), .004),   .86, 1.16); fl = fill @ np.array([.3, .59, .11], 'f4'); ls = cv2.GaussianBlur(lum, (0, 0), 1.); core = ((cm > 0) & (ls < .058) & (ls < fl * .78)).astype('u1'); core = cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((2, 2), 'u1')); grow = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype('f4') * np.clip((fl * 1.15 - ls) / np.maximum(fl, .01) * 6, 0, 1); w = cv2.GaussianBlur(grow, (0, 0), 1.1) * np.clip(got * 1.2, 0, 1); w = np.clip(w * 1.25, 0, 1)[..., None]; lin = lin * (1 - w) + np.maximum(fill, 0) * .94 * grain[..., None] * w
        s = np.clip(lin, 0, 1) ** (1 / 2.2); s = grade((s * 255).astype('u1')); u = (s * 255).astype('f4'); u = np.clip(u + .55 * (u - cv2.GaussianBlur(u, (0, 0), 1.1)), 0, 255).astype('u1')                                    # the photo's own pixel is 0.6 m: a touch of sharpening
        Image.fromarray(u[M:-M, M:-M]).save(SITE + f'q/{nm}-c.webp', quality=74, method=6)
        P = np.arange(N) - .5; XX, YY = np.meshgrid(P, P); zz = cv2.remap(z, XX.astype('f4'), YY.astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); base = float(np.floor(zz.min())); far = t[2] >= .72 and t[3] != 'lake'; zz = cv2.GaussianBlur(zz, (0, 0), .6)[::2, ::2] if far else zz; v = np.clip(np.round((zz - base) / .035), 0, 65535).astype('u4'); Image.fromarray(np.dstack([v >> 8, v & 255, v * 0]).astype('u1')).save(SITE + f'q/{nm}-h.webp', lossless=True, quality=85, method=5)
        q = [os.path.getsize(SITE + f'q/{nm}-{s_}.webp') for s_ in 'ch']; tot[0] += q[0]; tot[1] += q[1]; out.append([nm, (x - OX) / 1000, -(y + 500 - OY) / 1000, base, 0, round(float(np.percentile(zz, 60)) / 1000, 3), int(far)]); print(nm, t[2:], 'points cover', round(cov, 2), 'boulders', round(rk * 100, 1), '%', [w // 1000 for w in q], 'KB', flush=True)
        if SHOW: Image.fromarray(np.hstack([c, u, (np.clip(nx * -.5 + ny * .5 + nz * .7, 0, 1) * 255)[..., None].repeat(3, 2).astype('u1')])).save(W + f'show_{nm}.jpg', quality=90)
    if not only: json.dump(out, open(W + 'close.json', 'w'))
    print(len(out), 'squares', [round(t_ / 1e6, 1) for t_ in tot], 'MB')
