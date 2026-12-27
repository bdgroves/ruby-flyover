"""One picture of all the trees: 8 kinds, 12 sides, 3 heights. Color + cutout, and surface direction + shade."""
from lib import *
F = '/home/claude/rc/imp/fr/'; K = ['p1', 'p2', 'p3', 'k1', 'f1', 's1', 'a1', 'a2']; A = np.zeros((3072, 3072, 4), 'u1'); N = np.zeros((3072, 3072, 3), 'u1'); N[:] = (128, 128, 200); out = []
def spread(c, a, n=10):                          # carry leaf color past the leaf edge so small sizes don't go dark
    w = (a > 20).astype('f4'); c = c.astype('f4') * w[..., None]
    for k in range(n):
        s = cv2.GaussianBlur(c, (0, 0), 1.5 + k); q = cv2.GaussianBlur(w, (0, 0), 1.5 + k); m = w < .5; g = m & (q > .02); c[g] = s[g] / q[g][:, None]; w[g] = 1
    c[w < .5] = c[w > .5].mean(0); return np.clip(c, 0, 255)
for i, k in enumerate(K):
    if not os.path.exists(F + k + '.json'): out.append([1, .3]); print('missing', k); continue
    q = json.load(open(F + k + '.json')); out.append([q['H'], q['R']])
    for f in range(36):
        g = f if os.path.exists(f'{F}{k}_{f:02d}_n.png') else 0 if f < 13 else 14; f0 = f; c = cv2.imread(f'{F}{k}_{g:02d}_c.png', cv2.IMREAD_UNCHANGED); n = cv2.imread(f'{F}{k}_{g:02d}_n.png', cv2.IMREAD_UNCHANGED); a = c[..., 3].astype('f4'); pm = lambda b: rs(b[..., :3][..., ::-1].astype('f4') * (b[..., 3:] / 255.), 128, 256); al = rs(a, 128, 256); na = rs(n[..., 3].astype('f4'), 128, 256); C_ = pm(c) / np.maximum(al / 255, .02)[..., None]; N_ = pm(n) / np.maximum(na / 255, .02)[..., None]
        al[0], al[-1], al[:, 0], al[:, -1] = 0, 0, 0, 0; y, x = (i // 2 * 3 + f // 12) * 256, (i % 2 * 12 + f % 12) * 128; A[y:y + 256, x:x + 128, :3] = spread(C_, al); A[y:y + 256, x:x + 128, 3] = np.clip(al * 1.08, 0, 255); N[y:y + 256, x:x + 128] = spread(N_, na)
    print(k, q, 'mean leaf color', A[(i // 2 * 768):(i // 2 * 768 + 768), (i % 2 * 1536):(i % 2 * 1536 + 1536)][..., :3][A[(i // 2 * 768):(i // 2 * 768 + 768), (i % 2 * 1536):(i % 2 * 1536 + 1536), 3] > 200].mean(0).round())
for sz, s in ((3072, ''), (1536, '-s')):
    a = A if sz == 3072 else rs(A, sz, sz); Image.fromarray(a, 'RGBA').save(SITE + f'tree-c{s}.webp', quality=82, alpha_quality=88, method=5, exact=True); Image.fromarray(N if sz == 3072 else rs(N, sz, sz)).save(SITE + f'tree-n{s}.webp', quality=78, method=5); print(sz, os.path.getsize(SITE + f'tree-c{s}.webp') // 1000, os.path.getsize(SITE + f'tree-n{s}.webp') // 1000, 'KB')
json.dump(out, open(W + 'trees.json', 'w'))
