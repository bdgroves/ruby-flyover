"""Blender files of scanned trees from Poly Haven (CC0), cut into 90 MB pieces for a git branch."""
import sys, time
from pathlib import Path
import requests
O = Path('out'); O.mkdir(exist_ok=True); H = {'User-Agent': 'map-data-fetch/1.0'}
def get(u):
    for k in range(4):
        try: r = requests.get(u, headers=H, timeout=600); r.raise_for_status(); return r
        except Exception as ex: print(u, ex, flush=True); time.sleep(5)
for k in sys.argv[1:]:
    f = get('https://api.polyhaven.com/files/' + k).json(); g = f['blend']['1k']['blend']; tot = g['size'] + sum(i['size'] for i in g['include'].values()); print(k, 'blend', round(g['size'] / 1e6, 1), 'MB, with pictures', round(tot / 1e6, 1), flush=True)
    d = O / k; d.mkdir(exist_ok=True); b = get(g['url']).content; P = 90_000_000
    for j in range(0, len(b), P): (d / f'{k}.blend.{j // P:02d}').write_bytes(b[j:j + P])
    for p, i in g['include'].items(): q = d / p; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(get(i['url']).content)
