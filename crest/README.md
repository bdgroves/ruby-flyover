# The Ruby Crest: a live 3D flight along the whole Ruby Crest Trail

One long August day from Harrison Pass to Roads End, in the browser. Real lidar ground, real sun and stars, the
record runners on the trail, three seasons, and the ice-age glaciers.

## How it is made

1. **Fetch on GitHub Actions** (`.github/workflows/crest.yml`, run by hand): `vectors`, `ground`, `trees`, `late`. Each pushes to a side branch (`crest-vectors`, `crest-ground`, `crest-trees`, `crest-late`).
2. **Bake** (`bake/`), in this order: `base.py`, `fine.py 1440`, `ice.py 2900 2985 3060`, `seasons2.py x`, `data.py`, `pack.py`. The C helpers `horizon.c` (skylines for the moving shadows) and `ice.c` (glacier model) are built with gcc first. Paths at the top of `lib.py` point at the workspace they were baked in.
3. **Page** (`page/`): `join.sh` glues the five scripts into `app.js` and the About box into `index.html`. three.js r128 comes from the Three Sisters flight.
4. `bake/shoot.js` renders stills with headless Chromium to check the look.

## Change the flight

In `page/4-flight.js`: `K` is the camera (what to look at, which side the camera stands on, how high, how far), `CH` the captions, `PL` the places in Explore.

## Real, modeled, invented

Real: ground (USGS lidar, 2021, 1 m by the trail), photos (USDA NAIP, August and September 2024), tree positions and heights (lidar), trail and lakes (OpenStreetMap), sun, moon, planets and stars for August 1, 2024, October color and winter snow (Sentinel-2), record times (fastestknowntime.com).

Modeled: the ice (shallow-ice model, tuned so the Lamoille Canyon glacier ends near Thomas Canyon Campground), the pace between Cole Campbell's splits, and all of Anna Fisher's pace except her finish.

Invented: clouds, haze, ripples, tree shapes and the backpacker.
