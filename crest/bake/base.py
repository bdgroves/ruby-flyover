"""Mid patches (the range, 22 x 10 km each) and the wide basins: color, slope+openness, heights, skylines, seasons."""
from lib import *
import subprocess
H = core2(); print('core', H.shape, float(H.min()), float(H.max()), flush=True)
wz, wt = load(G + 'wide_h.tif'); wz = fillnan(wz); WR = wt.a; wl, wb, wr, wtp = C.WIDE
def run_h(z, r, name, na=9, ns=0):
    z.astype('f4').tofile(W + 'q.f32'); subprocess.check_call(['./horizon', str(z.shape[1]), str(z.shape[0]), str(r), W + 'q.f32', W + name + '.u8', W + name + '.f32', str(na), '60', '30', str(ns)]); return np.fromfile(W + name + '.u8', 'u1').reshape(na, *z.shape) if na else None, np.fromfile(W + name + '.f32', 'f4').reshape(z.shape)
# --- skylines: 10 m over the core, set in 40 m basins so far ridges count
pad = 8000; r = 10.; l, b, r_, t = L - pad, B - pad, R + pad, T + pad; nx, nz = int((r_ - l) / r), int((t - b) / r)
X, Y = np.meshgrid((np.arange(nx) + .5) * r + l, t - (np.arange(nz) + .5) * r); base = cv2.remap(wz, ((X - wl) / WR - .5).astype('f4'), ((wtp - Y) / WR - .5).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
c10 = np.vstack([rs(np.asarray(H[i:i + 5000]), (R - L) / r, 1000) for i in range(0, H.shape[0], 5000)]); p = int(pad / r); d = np.zeros_like(base); d[p:p + c10.shape[0], p:p + c10.shape[1]] = 1
e = np.clip(ndi.distance_transform_edt(d) / 30, 0, 1); full = base.copy(); q = base[p:-p, p:-p]; full[p:-p, p:-p] = q + (c10 - q) * e[p:-p, p:-p].astype('f4'); np.save(W + 'c10.npy', c10)
hz, op = run_h(full, r, 'mid', 9, 16); hz = hz[:, p:-p, p:-p]; op = op[p:-p, p:-p]; np.save(W + 'open10.npy', op); print('skylines', hz.shape, hz.max(axis=(1, 2)) / 4, flush=True)
areas = []; n = C.STRIPS; hh = (T - B) // n
# --- seasons, as color shifts from satellite pictures of the same ground
def s2(name):
    s = rasterio.open(G + name + '.tif'); a = (s.read().astype('f4') / 255) ** 2 * 1.2; print(name, s.tags(), a.shape, flush=True); return a
import season; ratio, snow = season.make(s2)
for k in range(n):
    y1 = T - hh * k; y0 = y1 - hh; z = np.asarray(H[k * 5000:(k + 1) * 5000]).astype('f4'); lo, hi = max(0, k * 5000 - 40), min(H.shape[0], (k + 1) * 5000 + 40); zz = np.asarray(H[lo:hi]).astype('f4'); tw, th = 4096, int(round(4096 * hh / (R - L))); px = (R - L) / tw
    g = cv2.GaussianBlur(zz, (0, 0), px / 2 * .40); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 16; gz = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 16; gx, gz = [rs(q[k * 5000 - lo:k * 5000 - lo + 5000], tw, th) for q in (gx, gz)]
    o = rs(op[k * 1000:(k + 1) * 1000], tw, th, cv2.INTER_LINEAR); fineo = cv2.GaussianBlur(zz, (0, 0), 9) - zz; fineo = rs(fineo[k * 5000 - lo:k * 5000 - lo + 5000], tw, th); o = np.clip(o * (1 - np.clip(fineo / 14, -.10, .35)), 0, 1); webp(np.dstack([enc(gx), enc(gz), o * 255]).astype('u1'), f'm{k}-n', 78)
    c = cv2.imread(G + f'core{k}_c.jpg')[..., ::-1]; c = grade(rs(c, tw, th)); webp((c * 255).astype('u1'), f'm{k}-c', 76); h16(cv2.resize(cv2.GaussianBlur(z, (0, 0), 4), (881, 401), interpolation=cv2.INTER_LINEAR), f'm{k}-h')
    for j in range(3): webp(rs(np.moveaxis(hz[j * 3:j * 3 + 3, k * 1000:(k + 1) * 1000], 0, -1), 2048, 931), f'm{k}-z{j}', 80)
    a = np.dstack([ratio[k * 1000:(k + 1) * 1000], snow[k * 1000:(k + 1) * 1000]]); Image.fromarray(rs(a, 1408, 640).astype('u1'), 'RGBA').save(SITE + f'm{k}-s.webp', quality=82, method=5, exact=True, alpha_quality=80)
    areas.append(dict(id=f'm{k}', x0=(L - OX) / 1000, z0=-(y1 - OY) / 1000, w=(R - L) / 1000, d=hh / 1000, nx=881, nz=401, step=.025)); print('mid', k, flush=True)
# mesh corner heights: sample at posts, not cell centers
for k in range(n):
    xs = np.arange(881) * 12.5 - .5; ys = np.arange(401) * 12.5 - .5 + k * 5000; lo, hi = max(0, k * 5000 - 60), min(H.shape[0], (k + 1) * 5000 + 60); zz = cv2.GaussianBlur(np.asarray(H[lo:hi]).astype('f4'), (0, 0), 4); XX, YY = np.meshgrid(xs, ys - lo); h16(cv2.remap(zz, XX.astype('f4'), YY.astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), f'm{k}-h')
# --- wide
whz, wop = run_h(rs(wz, wz.shape[1] // 2, wz.shape[0] // 2), 80., 'wide', 9, 12); s = wz.shape; tw, th = s[1], s[0]
gx = cv2.Sobel(wz, cv2.CV_32F, 1, 0, ksize=3) / (8 * WR); gz = cv2.Sobel(wz, cv2.CV_32F, 0, 1, ksize=3) / (8 * WR); webp(np.dstack([enc(gx), enc(gz), rs(wop, tw, th, cv2.INTER_LINEAR) * 255]).astype('u1'), 'w-n', 80)
import widecolor; webp(widecolor.make(tw, th), 'w-c', 80)
for j in range(3): webp(rs(np.moveaxis(whz[j * 3:j * 3 + 3], 0, -1), 1024, 1024 * th // tw), f'w-z{j}', 78)
st = 200.; nx, nz = int((wr - wl) / st) + 1, int((wtp - wb) / st) + 1; g = cv2.GaussianBlur(wz, (0, 0), 1.6); XX, YY = np.meshgrid(np.arange(nx) * st / WR - .5, np.arange(nz) * st / WR - .5); h16(cv2.remap(g, XX.astype('f4'), YY.astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), 'w-h')
areas.append(dict(id='w', x0=(wl - OX) / 1000, z0=-(wtp - OY) / 1000, w=(wr - wl) / 1000, d=(wtp - wb) / 1000, nx=nx, nz=nz, step=st / 1000)); json.dump(areas, open(W + 'areas.json', 'w')); print('base done')
