import json, sys, glob, os, numpy as np, cv2, rasterio
from PIL import Image
from scipy import ndimage as ndi
from pyproj import Transformer
Image.MAX_IMAGE_PIXELS = None
G = '/home/claude/rc/g/'; T_ = '/home/claude/rc/t/'; V = '/home/claude/rc/v/vectors/'; SITE = '/home/claude/rc/site/'; W = '/home/claude/rc/work/'
os.makedirs(SITE, exist_ok=True); os.makedirs(W, exist_ok=True); sys.path.insert(0, '/home/claude/ruby-flyover/crest')
import common as C
OX, OY = 632000., 4484000.                       # world origin; km, x east, y up, z south
L, B, R, T = C.CORE
UT = Transformer.from_crs(4326, 26911, always_xy=True); LL = Transformer.from_crs(26911, 4326, always_xy=True)
AZS = list(range(60, 301, 30))
def rs(a, w, h, f=cv2.INTER_AREA): return cv2.resize(a, (int(w), int(h)), interpolation=f)
def load(p):
    s = rasterio.open(p); v = s.read(1); t = s.tags(); z = v.astype('f4') * float(t['scale']) + float(t['offset']); z[v == 65535] = np.nan; return z, s.transform
def fillnan(z):
    m = ~np.isfinite(z)
    if m.any(): z = z[tuple(ndi.distance_transform_edt(m, return_distances=False, return_indices=True))]
    return z
def core2():                                     # the whole range at 2 m
    p = W + 'core2.npy'
    if not os.path.exists(p): np.save(p, np.vstack([fillnan(load(G + f'core{k}_h.tif')[0]) for k in range(C.STRIPS)]))
    return np.load(p, mmap_mode='r')
def webp(a, name, q, small=True, m=5):
    Image.fromarray(a).save(SITE + name + '.webp', quality=q, method=m)
    if small: h, w = a.shape[:2]; Image.fromarray(rs(a, w // 2, h // 2)).save(SITE + name + '-s.webp', quality=q, method=m)
def h16(z, name):
    v = np.round(np.clip(z, 0, 4095) * 16).astype('u4'); Image.fromarray(np.dstack([v >> 8, v & 255, v * 0]).astype('u1')).save(SITE + name + '.png', optimize=False, compress_level=9)
def enc(s): return np.clip(127.5 + 127.5 * s / np.sqrt(1 + s * s), 0, 255)
def grade(c, k=1.):                              # aerial photo to believable daylight color
    c = c.astype('f4') / 255; c = np.clip((c - np.array([.06, .07, .07], 'f4')) / .88, 0, 1); g = (c @ np.array([.3, .59, .11], 'f4'))[..., None]; return np.clip(g + (c - g) * 1.06, 0, 1).astype('f4')
