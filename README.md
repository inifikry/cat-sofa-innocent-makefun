[![make.fun · u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a](https://make.fun/badge/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a.svg)](https://make.fun/bounty/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a)
[![rank](https://make.fun/badge/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a/inifikry/cat-sofa-innocent-makefun/rank.svg)](https://make.fun/bounty/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a)
[![reward](https://make.fun/badge/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a/inifikry/cat-sofa-innocent-makefun/reward.svg)](https://make.fun/bounty/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a?utm_source=github&utm_medium=readme&utm_campaign=u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a)

# The Cat Who Definitely Didn't Touch the Sofa

One image, drawn by a program: a ginger cat sits primly beside a teal
sofa, halo tilted above its head, huge innocent eyes fixed on the
viewer, paws neatly together. The sofa tells the other story: a
cat-shaped dent pressed into the left cushion, the right cushion torn
open with stuffing bursting out, claw slashes down the armrest, a
toppled cushion spilling its filling on the rug, dusty paw prints
leading away, fur drifting through the air, and one last tuft of
stuffing still stuck to the cat's paw (and another on its head).

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x768 PNG, well under 1 MiB).

Pure Python standard library only: the scene is rasterised with
hand-written primitives (rectangles, ellipses, polygons, thick lines,
arcs) at 2x supersampling, downscaled for smooth edges, and encoded
with a small built-in PNG writer (`zlib` + `struct`). No image
libraries, no assets, no randomness: every run produces identical
bytes.
