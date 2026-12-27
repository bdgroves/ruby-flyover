"""2 km tiles by the trail at 1.4 m: photo, slope and openness from 1 m lidar, heights every 4 m, trees."""
from lib import *
import struct
SZ = int(sys.argv[1]) if len(sys.argv) > 1 else 1440; N = 501; only = sys.argv[2:] 
def nb(kind, x, y, m):                          # tile with a margin from its neighbours
    base = os.path.exists(G + f'n_{x}_{y}_{kind}.' + ('tif' if kind == 'h' else 'jpg')); out = None; H = core2()
    if kind == 'h':
        c0, r0 = (x - L) // 2, (T - y - 2000) // 2; k = m // 2; a = np.asarray(H[max(0, r0 - k):r0 + 1000 + k, max(0, c0 - k):c0 + 1000 + k]).astype('f4'); a = np.pad(a, ((max(0, k - r0), max(0, r0 + 1000 + k - H.shape[0])), (max(0, k - c0), max(0, c0 + 1000 + k - H.shape[1]))), mode='edge'); out = cv2.resize(a, (2000 + 2 * m, 2000 + 2 * m), interpolation=cv2.INTER_CUBIC)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                p = G + f'n_{x + 2000 * i}_{y + 2000 * j}_h.tif'
                if not os.path.exists(p): continue
                z = fillnan(load(p)[0]); X0, Y0 = m + 2000 * i, m - 2000 * j; a0, a1, b0, b1 = max(0, X0), min(2000 + 2 * m, X0 + 2000), max(0, Y0), min(2000 + 2 * m, Y0 + 2000); out[b0:b1, a0:a1] = z[b0 - Y0:b1 - Y0, a0 - X0:a1 - X0]
        return out
S2 = None
def sat():                                       # gentle color match between photo dates, from the satellite summer picture
    global S2
    if S2 is None: S2 = 1
    return S2
op = np.load(W + 'open10.npy'); tl = []; tiles = C.corridor()
def trees(x, y, c, h4):
    p = T_ + f'trees_{x}_{y}.npy'
    if not os.path.exists(p): return 0
    a = np.load(p); 
    if not len(a): return 0
    px, py = a[:, 0] / 10., 2000 - a[:, 1] / 10.; hh = a[:, 2] / 100.; keep = (hh < 32) & (px < 1999.5) & (py < 1999.5); px, py, hh, nd = px[keep], py[keep], hh[keep], a[keep, 3]
    H = core2(); el = np.asarray(H[(T - y - 2000) // 2:(T - y) // 2, (x - L) // 2:(x - L) // 2 + 1000])[(py / 2).astype(int), (px / 2).astype(int)]; cap_h = np.interp(el, [2300, 2700, 2950, 3150, 3300], [24, 20, 14, 7, 3.5]); keep = (hh < cap_h) & ~((nd < 34) & (hh > 6)); px, py, hh, nd, el = px[keep], py[keep], hh[keep], nd[keep], el[keep]
    rng = np.random.default_rng(x + y); o = rng.permutation(len(px)); px, py, hh, nd, el = px[o], py[o], hh[o], nd[o], el[o]; cap = 48000
    if len(px) > cap: k = np.argsort(-hh[:len(px)])[:cap]; k = rng.permutation(k); px, py, hh, nd, el = px[k], py[k], hh[k], nd[k], el[k]
    s = c.shape[0] / 2000; dk = cv2.erode(c, np.ones((3, 3), 'u1')); b = cv2.GaussianBlur(dk, (0, 0), .8); col = b[np.clip((py * s).astype(int), 0, c.shape[0] - 1), np.clip((px * s).astype(int), 0, c.shape[0] - 1)].astype('f4'); lum = col.mean(1); col = np.clip(col * (np.clip(66 / np.maximum(lum, 14), .55, 1.8))[:, None], 0, 255)
    # ground under the trunk, from the 1 m lidar; and which tree to stand there
    z = fillnan(load(G + f'n_{x}_{y}_h.tif')[0]); zb = cv2.GaussianBlur(z, (0, 0), .8)[np.clip(py.astype(int), 0, 1999), np.clip(px.astype(int), 0, 1999)]
    leafy = (golds(x, y, px, py) > .5) & (el < 2780); u = rng.random(len(px)); low = (hh < 2.7) | ((el > 2930) & (hh < 4.2)); pick = lambda p: np.searchsorted(np.cumsum(p), u * .9999)
    var = np.where(leafy, 6 + (u > .55), np.where(low, np.where(u < .72, 3, 1), np.where(el > 2750, pick([.30, .42, .18, .03, .07]), pick([.26, .18, .32, .02, .22])))).astype('u1')
    r, gr, bl = col.astype('u2').T; q = ((r >> 3) << 11) | ((gr >> 2) << 5) | (bl >> 3); rec = np.zeros(len(px), dtype=[('x', '<u2'), ('z', '<u2'), ('y', '<u2'), ('h', 'u1'), ('v', 'u1'), ('c', '<u2'), ('r', 'u1'), ('w', 'u1')]); rec['x'] = np.clip(px / 2000 * 65535, 0, 65535); rec['z'] = np.clip(py / 2000 * 65535, 0, 65535); rec['y'] = np.clip((zb - 1500) / .04, 0, 65535); rec['h'] = np.clip(hh * 5, 0, 255); rec['v'] = var; rec['c'] = q; rec['r'] = rng.integers(0, 256, len(px)); rec['w'] = rng.integers(0, 256, len(px)); rec.tofile(SITE + f'f/{name(x, y)}-t.bin'); return len(px)
GOLD = None
def golds(x, y, px, py):                         # leafy trees are the ones that turn: satellite red over green, October against August
    global GOLD
    if GOLD is None:
        f = lambda n: (rasterio.open(G + n + '.tif').read().astype('f4') / 255) ** 2 * 1.2
        a, b = f('summer_0'), f('fall_0'); GOLD = cv2.GaussianBlur(((b[0] / (b[1] + .004)) / (a[0] / (a[1] + .004))).astype('f4'), (0, 0), .7) * ((a[3] - a[0]) / (a[3] + a[0] + .01) > .30)
    i = np.clip(((x + px - L) / 10).astype(int), 0, GOLD.shape[1] - 1); j = np.clip(((T - (y + 2000 - py)) / 10).astype(int), 0, GOLD.shape[0] - 1); return (GOLD[j, i] - 1.18) / .3 + .5
def name(x, y): return f'{(x - 600000) // 1000:02d}_{(y - 4400000) // 1000:03d}'
os.makedirs(SITE + 'f', exist_ok=True); tot = 0
if __name__ == '__main__' and '--trees' in only:
    for x, y in tiles: c = cv2.imread(SITE + f'f/{name(x, y)}-c.webp')[..., ::-1]; t = trees(x, y, c, None); tot += t; tl.append([name(x, y), (x - OX) / 1000, -(y + 2000 - OY) / 1000, t])
    json.dump(tl, open(W + 'fine.json', 'w')); print('trees', tot)
elif __name__ == '__main__':
    for x, y in tiles:
        if only and name(x, y) not in only: continue
        m = 40; z = nb('h', x, y, m); p = 2000 / SZ; g = cv2.GaussianBlur(z, (0, 0), .55); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8; gz = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8; cut = lambda a: rs(a[m:-m, m:-m], SZ, SZ)
        big = cv2.GaussianBlur(z, (0, 0), 7) - z; sm = cv2.GaussianBlur(z, (0, 0), 1.8) - z; c0, r0 = (x - L) // 10, (T - y - 2000) // 10; o = rs(op[r0:r0 + 200, c0:c0 + 200], SZ, SZ, cv2.INTER_CUBIC); o = np.clip(o * (1 - np.clip(cut(big) / 9, -.10, .38)) * (1 - np.clip(cut(sm) / 1.6, -.10, .30)), 0, 1); nn = name(x, y)
        webp(np.dstack([enc(cut(gx)), enc(cut(gz)), o * 255]).astype('u1'), f'f/{nn}-n', 74); c = cv2.imread(G + f'n_{x}_{y}_c.jpg')[..., ::-1]; c = (grade(rs(c, SZ, SZ)) * 255).astype('u1'); webp(c, f'f/{nn}-c', 74)
        q = np.arange(N) * 4 - .5 + m; XX, YY = np.meshgrid(q, q); h16(cv2.remap(cv2.GaussianBlur(z, (0, 0), 1.3), XX.astype('f4'), YY.astype('f4'), cv2.INTER_LINEAR), f'f/{nn}-h'); t = trees(x, y, c, None); tot += t; tl.append([nn, (x - OX) / 1000, -(y + 2000 - OY) / 1000, t]); print(nn, t, sum(os.path.getsize(SITE + f'f/{nn}-{s}') for s in ('c.webp', 'n.webp', 'h.png')) // 1000, 'KB', flush=True)
    if not only: json.dump(tl, open(W + 'fine.json', 'w')); print('trees', tot)
