# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun competition](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/m1651/makefun-corgi-astronaut-ramen/rank.svg)](https://make.fun/leaderboard)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/m1651/makefun-corgi-astronaut-ramen/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

A pure-Python (standard library only) procedural illustration for the
make.fun competition "Corgi Astronaut Slurping Ramen in Zero Gravity".

`main.py` draws the whole scene from scratch — a hand-built raster canvas
with span-filled ellipses, polygons, rings and thick strokes, plus a
small bitmap font — and encodes it as a 1024×1024 PNG using `zlib` and
`struct`. No third-party packages and no network access are needed.

The picture: a cheerful corgi in a white astronaut suit with a glass
helmet bubble floats beside a big round cabin window overlooking Earth,
slurping instant ramen from a floating cup with chopsticks while broth
droplets, an escaped noodle loop and a fish cake drift around it in
zero gravity.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (falls back to `./entry.png` if `/output`
is not writable).
