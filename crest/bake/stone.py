"""Close-up surfaces from Poly Haven scans (CC0): lightness relative to its surroundings, surface direction, and height."""
from lib import *
S = '/home/claude/rc/stone/s/tex/'; L4 = ['marble_cliff_01', 'rocks_ground_01', 'leafy_grass', 'aerial_rocks_01']; hs = []
for i, k in enumerate(L4):
    d = cv2.imread(S + k + '_diff.jpg')[..., ::-1].astype('f4') / 255; n = cv2.imread(S + k + '_nor_.jpg')[..., ::-1].astype('f4'); h = cv2.imread(S + k + '_disp.jpg', 0).astype('f4')
    l = (d ** 2.2) @ np.array([.3, .59, .11], 'f4'); w = lambda a, s: cv2.GaussianBlur(np.pad(a, 256, mode='wrap'), (0, 0), s)[256:-256, 256:-256]
    r = l / np.maximum(w(l, 90 if i != 3 else 60), .02); r = r / r.mean(); q = np.clip(np.sqrt(r) * 127.5, 0, 255); h = h - w(h, 120); h = np.clip((h - np.percentile(h, 1)) / (np.percentile(h, 99) - np.percentile(h, 1)), 0, 1) * 255; hs.append(h)
    a = np.dstack([q, n[..., 0], n[..., 1]]).astype('u1'); print(k, d.shape, 'ratio p5/p95', np.percentile(r, [5, 95]).round(2), 'normal spread', n[..., :2].std().round(1))
    for sz, s in ((1024, ''), (512, '-s')): Image.fromarray(rs(a, sz, sz)).save(SITE + f'd{i}{s}.webp', quality=82, method=6)
for sz, s in ((1024, ''), (512, '-s')):
    Image.fromarray(rs(np.dstack(hs[:3]).astype('u1'), sz, sz)).save(SITE + f'dh{s}.webp', quality=70, method=6); Image.fromarray(rs(hs[3].astype('u1'), sz, sz)).save(SITE + f'dg{s}.webp', quality=70, method=6)
print([(f, os.path.getsize(SITE + f) // 1000) for f in sorted(os.listdir(SITE)) if f[0] == 'd' and f.endswith('.webp')])
