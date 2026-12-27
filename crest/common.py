"""Shared frame for the whole-crest flight. UTM 11N (EPSG:26911), metres."""
import json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
CRS = 'EPSG:26911'
CORE = (621000, 4462000, 643000, 4512000)          # left, bottom, right, top: the range, 2 m
WIDE = (565000, 4412000, 695000, 4562000)          # the basins around it, 40 m
STRIPS = 5
TRAIL = np.array(json.loads((HERE / 'trail_utm.json').read_text()))
CANYON = np.array(json.loads((HERE / 'canyon_utm.json').read_text()))


def walk(p, step=50.):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.arange(0, s[-1], step)
    return np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]


def corridor(size=2000, trail=1300, canyon=700):
    """2 km tiles (left, bottom) near the trail or the Lamoille Canyon floor."""
    out = set()
    for line, r in ((walk(TRAIL), trail), (walk(CANYON), canyon)):
        for x, y in line:
            for dx in (-r, 0, r):
                for dy in (-r, 0, r): out.add((int((x + dx) // size * size), int((y + dy) // size * size)))
    return sorted(out, key=lambda t: (-t[1], t[0]))
