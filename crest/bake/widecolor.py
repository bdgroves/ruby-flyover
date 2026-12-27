from lib import *
def make(tw, th):
    """Satellite color for the basins, matched to the aerial photo where they meet."""
    a = rasterio.open(G + 'wide_summer_0.tif'); v = (a.read().astype('f4') / 255) ** 2 * 1.2; v = np.moveaxis(v, 0, -1)
    if os.path.exists(G + 'wide_summer_1.tif'):
        b = np.moveaxis((rasterio.open(G + 'wide_summer_1.tif').read().astype('f4') / 255) ** 2 * 1.2, 0, -1); m = v.max(-1) <= .001; v[m] = b[m]
    v = np.clip(v / .30, 0, 1) ** (1 / 2.2); core = np.vstack([rs(grade(cv2.imread(G + f'core{k}_c.jpg')[..., ::-1]), (R - L) / 40, (T - B) / C.STRIPS / 40) for k in range(C.STRIPS)]); wl, wb, wr, wt = C.WIDE; i, j = int((L - wl) / 40), int((wt - T) / 40); q = v[j:j + core.shape[0], i:i + core.shape[1]]
    q = q.copy()
    for c in range(3): k = float(np.clip(core[..., c].std() / q[..., c].std(), .7, 1.3)); v[..., c] = (v[..., c] - q[..., c].mean()) * k + core[..., c].mean()
    return (np.clip(v, 0, 1) * 255).astype('u1')
