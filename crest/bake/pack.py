"""Pack the baked files into a few big ones, into rc/out/, ready to serve."""
from lib import *
import shutil
O = '/home/claude/rc/out/'; shutil.rmtree(O, ignore_errors=True); os.makedirs(O + 'vendor')
def rd(p): return open(p, 'rb').read()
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
        it += [(f'{i}-h', rd(SITE + f'{i}-h.png')), (f'{i}-s', rd(SITE + f'{i}-s.webp'))]
    it += [('ice-t', rd(SITE + 'ice-t.webp')), ('ice-h', rd(SITE + 'ice-h.png')), ('sea', rd(SITE + 'sea.png'))]; size.append(write(f'base{s}.bin', it))
F = sorted(D['fine'], key=lambda f: (-f[2], f[1])); N = 6; tot = [0, 0]                                      # south to north, the way the trail goes
for g in range(0, len(F), N):
    for q, s in enumerate(('', '-s')):
        it = []
        for f in F[g:g + N]:
            i = f[0]; it += [(f'{i}-c', rd(SITE + f'f/{i}-c{s}.webp')), (f'{i}-n', rd(SITE + f'f/{i}-n{s}.webp')), (f'{i}-h', rd(SITE + f'f/{i}-h.png'))]
            if f[3]: it.append((f'{i}-t', rd(SITE + f'f/{i}-t.bin')[:96000 if s else None]))
        tot[q] += write(f'tiles-{g // N}{s}.bin', it)
    for f in F[g:g + N]: f[4:] = [g // N]
D['fine'] = F; D['bytes'] = size; json.dump(D, open(O + 'data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
for p in ('index.html', 'app.js', 'vendor/three.min.js', 'vendor/LICENSE'): shutil.copy(SITE + p, O + p)
print('base MB', [round(s / 1e6, 1) for s in size], 'tiles MB', [round(t / 1e6, 1) for t in tot], len(os.listdir(O)), 'files'); print([(p, round(os.path.getsize(O + p) / 1e6, 1)) for p in sorted(os.listdir(O)) if p.endswith('.bin')])
