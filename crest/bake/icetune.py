from ice import *
import time
def coarse(ela, yrs, name, k=2, bm='0.7', ga='0.0085', gc='0.0045'):
    nx2, nz2 = nx // k, nz // k; b2 = rs(bed, nx2, nz2).astype('f4'); b2.tofile(W + 'b2.f32'); E = (ela - 260 * south - 60 * np.clip(-west, -.5, .5) + (Y - 4490000) / 1000 * -3.5).astype('f4'); rs(E, nx2, nz2).astype('f4').tofile(W + 'e2.f32')
    subprocess.check_call(['./ice', str(nx2), str(nz2), str(DX * k), W + 'b2.f32', W + 'e2.f32', W + name + '.f32', ga, gc, bm, str(yrs)], stderr=open(W + name + '.log', 'w')); return np.fromfile(W + name + '.f32', 'f4').reshape(nz2, nx2)
def rep(h, d):
    can = [(x, y, float(h[int((t - y) / d), int((x - l) / d)])) for x, y in C.CANYON]; q = [i for i, v in enumerate(can) if v[2] > 10]; lab, k = ndi.label(h > 10); sz = ndi.sum(h > 10, lab, range(1, k + 1)); return dict(area=round(float((h > 5).sum()) * d * d / 1e6), n=int((sz * d * d > 1e5).sum()), hmax=round(float(h.max())), can_max=round(max(v[2] for v in can)), lamoille_km=(len(can) - 1 - q[0]) * .05 if q else 0)
if __name__ == '__main__':
    for e in sys.argv[1:]:
        t0 = time.time(); h = coarse(float(e), 500, 'tune'); print(e, rep(h, 200), round(time.time() - t0), 's', flush=True)
