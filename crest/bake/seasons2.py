"""Season sheets for the range and the basins, and basin color matched at the valley floor."""
from lib import *
import season
def s2(name): return (rasterio.open(G + name + '.tif').read().astype('f4') / 255) ** 2 * 1.2
gold = sys.argv[1]; r, sn = season.make(s2, gold); n = C.STRIPS
for k in range(n): a = np.dstack([r[k * 1000:(k + 1) * 1000], sn[k * 1000:(k + 1) * 1000]]); Image.fromarray(rs(a, 1408, 640).astype('u1'), 'RGBA').save(SITE + f'm{k}-s.webp', quality=82, method=5, exact=True, alpha_quality=80)
wl, wb, wr, wt = C.WIDE; S = s2('wide_summer_0'); F = s2('wide_gold_0'); N = s2('wide_winter_0'); th, tw = S.shape[1:]; ls = np.tensordot([.3, .59, .11], S, 1) + .004; lf = np.tensordot([.3, .59, .11], F[:3], 1) + .004; ok = F[:3].min(0) > .002; k = lf / ls; k = np.clip(k / np.median(k[ok]), .72, 1.45)
R_ = np.dstack([np.where(ok, np.clip((F[i] + .004) / lf / ((S[i] + .004) / ls) * k, .3, 3.2), 1.) for i in range(3)]); R_ = np.clip(np.sqrt(R_) / 2 * 255, 1, 255); nd = (N[1] - N[4]) / (N[1] + N[4] + 1e-3); snow = np.clip((nd - .05) / .5, 0, 1) * np.clip(N[1] / .10, 0, 1); a = np.dstack([R_, cv2.GaussianBlur(snow.astype('f4'), (0, 0), .8) * 254 + 1]).astype('f4'); Image.fromarray(rs(a, 1300, 1500).astype('u1'), 'RGBA').save(SITE + 'w-s.webp', quality=80, method=5, exact=True, alpha_quality=80); print('snow share', float((snow > .5).mean()), 'gold cover', float(ok.mean()))
v = np.clip(np.moveaxis(S, 0, -1) / .30, 0, 1) ** (1 / 2.2); core = np.vstack([rs(grade(cv2.imread(G + f'core{k}_c.jpg')[..., ::-1]), (R - L) / 40, (T - B) / n / 40) for k in range(n)]); z = rs(np.load(W + 'c10.npy'), core.shape[1], core.shape[0]); i, j = int((L - wl) / 40), int((wt - T) / 40); q = v[j:j + core.shape[0], i:i + core.shape[1]].copy(); m = z < 2050
print('low ground', float(m.mean()), 'photo', core[m].mean(0), 'satellite', q[m].mean(0))
for c in range(3): f = float(np.clip(core[..., c][m].std() / q[..., c][m].std(), .75, 1.25)); v[..., c] = (v[..., c] - q[..., c][m].mean()) * f + core[..., c][m].mean()
webp((np.clip(v, 0, 1) * 255).astype('u1'), 'w-c', 80)
