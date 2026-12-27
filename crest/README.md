# The Ruby Crest: a live 3D flight along the whole Ruby Crest Trail

One long August day from Harrison Pass to Roads End, in the browser. Real lidar ground, real sun and stars, the
record runners on the trail, three seasons, and the ice-age glaciers.

## How it is made

1. **Fetch on GitHub Actions** (`.github/workflows/crest.yml`, run by hand): `vectors`, `ground`, `trees`, `late`, `close` (half-meter ground straight from the lidar points, plus the full-resolution photo, for the squares in `close_tiles.json`), `stone` (scanned rock and grass) and `models` (Blender files of scanned conifers). Each pushes to a side branch named `crest-` plus the job.
2. **Bake** (`bake/`), in this order: `base.py`, `fine.py 1440`, `ice.py 2900 2985 3060`, `seasons2.py x`, `data.py`, `stone.py`, `close.py`, `close.py --shrubs`, `treeatlas.py`, `pack.py`. The C helpers `horizon.c` (skylines for the moving shadows) and `ice.c` (glacier model) are built with gcc first. Paths at the top of `lib.py` point at the workspace they were baked in.
3. **Trees** (`grow/`): `aspen.mjs` and `bush.mjs` grow aspens and shrubs with EZ-Tree; `bake.py` photographs those and the scanned conifers in Blender from 12 sides and 3 heights, once for color and once for surface direction. The page draws each tree as the picture that faces you.
4. **Page** (`page/`): `join.sh` glues the six scripts into `app.js` and the About box into `index.html`. three.js r128 comes from the Three Sisters flight.
5. `bake/shoot.js` renders stills with headless Chromium to check the look.

## What makes it look real up close

- `2b-close.js` loads 500 m squares near the camera: half-meter heights where the flight gets within 720 m, 1 m elsewhere, both under the 0.6 m aerial photo.
- `close.py` works out where the sun was when the photo was taken, takes the photo's shading and tree shadows back out, and puts back boulders the lidar software had dropped from "ground".
- Two depth pictures from the sun give every tree and rock a live shadow. Far shadows still come from the baked skylines.
- The whole page has to stay under 256 MiB to fit in a Claude artifact. `pack.py` prints the total.

## Change the flight

In `page/4-flight.js`: `K` is the camera (what to look at, which side the camera stands on, how high, how far), `CH` the captions, `PL` the places in Explore.

## Real, modeled, invented

Real: ground (USGS lidar, 2021, 1 m by the trail, half a meter where the camera flies low), photos (USDA NAIP, August and September 2024), tree positions and heights (lidar), trail and lakes (OpenStreetMap), sun, moon, planets and stars for August 1, 2024, October color and winter snow (Sentinel-2), record times (fastestknowntime.com).

Modeled: the ice (shallow-ice model, tuned so the Lamoille Canyon glacier ends near Thomas Canyon Campground), the pace between Cole Campbell's splits, and all of Anna Fisher's pace except her finish.

Guessed: which kind of tree stands where, and the shrubs (they stand on dark spots in the photo).

Invented or borrowed: clouds, haze, ripples, the tree models, the fine grain of rock and grass, and the backpacker.

## Credits

Scanned conifers, rock and grass: [Poly Haven](https://polyhaven.com) (CC0). Aspens and shrubs: [EZ-Tree](https://github.com/dgreenheck/ez-tree) by Daniel Greenheck (MIT). three.js (MIT).
