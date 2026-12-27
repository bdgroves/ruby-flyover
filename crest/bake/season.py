from lib import *
def sun(d, h):  # rough sun at satellite time
    dec = np.radians(23.44) * np.sin(2 * np.pi * (d - 81) / 365.25); la = np.radians(40.5); H = np.radians(15 * (h - 12)); el = np.arcsin(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(H)); az = np.arctan2(-np.sin(H) * np.cos(dec), np.cos(la) * np.sin(dec) - np.sin(la) * np.cos(dec) * np.cos(H)); return az, el
def make(s2, fall='fall_0', q=None):
    z = np.load(W + 'c10.npy'); gx = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 80; gz = cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 80; n = 1 / np.sqrt(1 + gx * gx + gz * gz)
    def ill(d):
        a, e = sun(d, 11.2); return np.clip((-gx * np.sin(a) * np.cos(e) + gz * np.cos(a) * np.cos(e) + np.sin(e)) * n, .16, 1) * .85 + .15
    S, Wn = s2('summer_0'), s2('winter_0'); lum = lambda a: np.tensordot([.3, .59, .11], a[:3], 1); ls = lum(S) + .004; leaf = np.clip(((S[3] - S[0]) / (S[3] + S[0] + .01) - .30) / .2, 0, 1); out = None; best = None
    for nm in ('fall_0', 'fall_2'):              # October 5 of 2022 and 2023: keep whichever caught each stand further along
        F = s2(nm); lf = lum(F) + .004; k = lf / ls * ill(232) / ill(278); k = np.clip(k / np.median(k), .72, 1.45); snowy = (F[1] - F[4]) / (F[1] + F[4] + .001) > .35; c = [np.clip(((F[i] + .004) / lf) / ((S[i] + .004) / ls), .3, 3.2) for i in range(3)]; rg = np.where(snowy, -1, cv2.GaussianBlur((F[0] / (F[1] + .004)).astype('f4'), (0, 0), 1.2))
        c = [np.where(snowy, 1., ci * k) for ci in c]
        if out is None: out, best = c, rg
        else: m = rg > best; out = [np.where(m, x, y) for x, y in zip(c, out)]
    g = 1 + .75 * leaf; l3 = .3 * out[0] + .59 * out[1] + .11 * out[2]; out = [np.clip(l3 * (o / l3) ** g * (1 + .22 * leaf), .25, 3.4) for o in out]        # the gold, turned up a bit
    r = np.dstack([cv2.GaussianBlur(o.astype('f4'), (0, 0), .8) for o in out]); r = np.clip(np.sqrt(r) / 2 * 255, 1, 255)
    nd = (Wn[1] - Wn[4]) / (Wn[1] + Wn[4] + 1e-3); snow = np.clip((nd - .05) / .5, 0, 1) * np.clip(Wn[1] / .10, 0, 1); snow = cv2.GaussianBlur(snow.astype('f4'), (0, 0), .8) * 254 + 1
    return r.astype('u1'), snow.astype('u1')
