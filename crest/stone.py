"""Scanned rock, scree and grass, and a few scanned trees and shrubs, from Poly Haven (all CC0, public domain)."""
import json, time
from pathlib import Path
import requests
O = Path('out'); O.mkdir(exist_ok=True); H = {'User-Agent': 'map-data-fetch/1.0'}
def get(u):
    for k in range(4):
        try: r = requests.get(u, headers=H, timeout=120); r.raise_for_status(); return r
        except Exception as ex: print(u, ex, flush=True); time.sleep(5)
A = 'https://api.polyhaven.com/'
tx = get(A + 'assets?type=textures').json(); md = get(A + 'assets?type=models').json()
json.dump({'textures': {k: [v.get('categories'), v.get('tags'), v.get('dimensions')] for k, v in tx.items()}, 'models': {k: [v.get('categories'), v.get('tags'), v.get('dimensions')] for k, v in md.items()}}, open(O / 'polyhaven.json', 'w'))
want = ['aerial_rocks_01', 'aerial_rocks_02', 'aerial_rocks_04', 'aerial_grass_rock', 'aerial_ground_rock', 'rock_face_03', 'rock_face', 'rock_face_02', 'cliff_side', 'rocks_ground_01', 'rocks_ground_02', 'rocks_ground_04', 'rocks_ground_05', 'rocks_ground_06', 'rocks_ground_08', 'rocky_terrain', 'rocky_terrain_02', 'rocky_terrain_03', 'gravel_ground_01', 'gravelly_sand', 'coast_sand_rocks_02', 'sparse_grass', 'leafy_grass', 'rocky_trail', 'rocky_trail_02', 'forrest_ground_01', 'mountain_rocks', 'marble_cliff_01', 'marble_cliff_02', 'marble_cliff_03', 'marble_cliff_04', 'marble_cliff_05', 'dry_ground_rocks', 'grass_path_2', 'limestone_rock', 'slate_rock', 'rock_boulder_dry', 'rock_boulder_cracked', 'rock_06', 'rock_ground', 'rock_ground_02', 'rock_wall_08', 'rock_pitted_mossy', 'ganges_river_pebbles']
for k in want:
    if k not in tx: print('no texture', k); continue
    f = get(A + 'files/' + k).json(); d = O / 'tex'; d.mkdir(exist_ok=True)
    for m in ('Diffuse', 'nor_gl', 'Displacement'):
        try: u = f[m]['1k']['jpg']['url']; (d / f'{k}_{m[:4].lower()}.jpg').write_bytes(get(u).content)
        except Exception as ex: print(k, m, 'missing', ex)
print('texture files', len(list((O / 'tex').iterdir())))
for k, v in md.items():
    t = ' '.join((v.get('categories') or []) + (v.get('tags') or []) + [k]).lower()
    if not any(w in t for w in ('tree', 'pine', 'shrub', 'conifer', 'sapling', 'boulder', 'bush')): continue
    print('model', k, v.get('categories'), v.get('tags'), flush=True)
    if not any(w in k for w in ('pine', 'fir', 'shrub', 'tree', 'boulder', 'dead')): continue
    f = get(A + 'files/' + k).json()
    try:
        g = f['gltf']['1k']['gltf']; tot = g['size'] + sum(i['size'] for i in g['include'].values())
        if tot > 90e6: print('  too big', k, tot); continue
        d = O / 'mod' / k; d.mkdir(parents=True, exist_ok=True); (d / f'{k}.gltf').write_bytes(get(g['url']).content)
        for p, i in g['include'].items(): q = d / p; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(get(i['url']).content)
        print('  got', k, round(tot / 1e6, 1), 'MB', flush=True)
    except Exception as ex: print('  model', k, ex)
