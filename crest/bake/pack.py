"""Pack the baked files into a few big ones, into rc/out/, ready to serve."""
from lib import *
import shutil, io
O = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/rc/out/'; shutil.rmtree(O, ignore_errors=True); os.makedirs(O + 'vendor')
def rd(p): return open(p, 'rb').read()
def lossless(p): o = io.BytesIO(); Image.open(p).save(o, 'WEBP', lossless=True, quality=85, method=5); return o.getvalue()
def write(name, items):
    h, o = {}, 0; body = []
    for k, b in items: h[k] = [o, len(b)]; body.append(b); pad = (-len(b)) % 8; body.append(b'\0' * pad); o += len(b) + pad
    j = json.dumps(h, separators=(',', ':')).encode(); open(O + name, 'wb').write(len(j).to_bytes(4, 'little') + j + b''.join(body)); return os.path.getsize(O + name)
D = json.load(open(SITE + 'data.json')); size = []
for s in ('', '-s'):
    it = []
    for a in D['areas']:
        i = a['id']
        for k in ('c', 'n', 'z0', 'z1', 'z2'): it.append((f'{i}-{k}', rd(SITE + f'{i}-{k}{s}.webp')))
        it += [(f'{i}-h', lossless(SITE + f'{i}-h.png')), (f'{i}-s', rd(SITE + f'{i}-s.webp'))]
    it += [('ice-t', rd(SITE + 'ice-t.webp')), ('ice-h', rd(SITE + 'ice-h.png')), ('sea', rd(SITE + 'sea.png'))] + [(k, rd(SITE + f'{k}{s}.webp')) for k in ('d0', 'd1', 'd2', 'd3', 'dh', 'dg', 'tree-c', 'tree-n')]; size.append(write(f'base{s}.bin', it))
F = sorted(D['fine'], key=lambda f: (-f[2], f[1])); N = 6; tot = [0, 0, 0]                                   # south to north, the way the trail goes
for g in range(0, len(F), N):                                                                                  # heights and trees are shared; the pictures come in two sizes
    it = []
    for f in F[g:g + N]:
        i = f[0]; it.append((f'{i}-h', lossless(SITE + f'f/{i}-h.png')))
        if f[3]: it.append((f'{i}-t', rd(SITE + f'f/{i}-t.bin')))
    tot[2] += write(f'tiles-{g // N}.bin', it)
    for q, s in enumerate(('', '-s')): tot[q] += write(f'pics-{g // N}{s}.bin', [x for f in F[g:g + N] for x in ((f'{f[0]}-c', rd(SITE + f'f/{f[0]}-c{s}.webp')), (f'{f[0]}-n', rd(SITE + f'f/{f[0]}-n{s}.webp')))])
    for f in F[g:g + N]: f[4:] = [g // N]
D['trees'] = json.load(open(W + 'trees.json')); Q = json.load(open(W + 'close.json')) if os.path.exists(W + 'close.json') else []; Q.sort(key=lambda f: (f[6], -f[2], f[1])); ct = 0
for g in range(0, len(Q), 8):                                                                                 # 500 m squares of half-meter ground, eight to a pack
    ct += write(f'close-{g // 8}.bin', [x for f in Q[g:g + 8] for x in ((f'{f[0]}-c', rd(SITE + f'q/{f[0]}-c.webp')), (f'{f[0]}-h', rd(SITE + f'q/{f[0]}-h.webp')), (f'{f[0]}-b', rd(SITE + f'q/{f[0]}-b.bin')))])
    for f in Q[g:g + 8]: f[4] = g // 8
D['close'] = Q; print('close', len(Q), 'squares', round(ct / 1e6, 1), 'MB'); D['fine'] = F; D['bytes'] = size; json.dump(D, open(O + 'data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
for p in ('index.html', 'app.js', 'vendor/three.min.js', 'vendor/LICENSE'): shutil.copy(SITE + p, O + p + ('.txt' if p.endswith('LICENSE') else ''))
print('base MB', [round(s / 1e6, 1) for s in size], 'tiles MB', [round(t / 1e6, 1) for t in tot], len(os.listdir(O)), 'files', 'all', round(sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(O) for f in fs) / 1048576, 1), 'MiB of 256'); print([(p, round(os.path.getsize(O + p) / 1e6, 1)) for p in sorted(os.listdir(O)) if p.endswith('.bin')])
