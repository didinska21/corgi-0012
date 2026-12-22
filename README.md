# Noodles in Orbit: Corgi Slurps First, Gravity Later

[![make.fun · u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/didinska21/corgi-0012/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/didinska21/corgi-0012/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

A cheerful corgi in a tiny astronaut suit floats before a huge window over
Earth, slurping instant ramen with chopsticks — while the escaped noodles
form a spiral orbit around its helmet, with broth spheres, narutomaki, egg
and green onion drifting in zero gravity.

## Run

```sh
python3 main.py
```

Writes one deterministic 1024x1024 PNG to `/output/entry.png`
(falling back to `./entry.png` when `/output` is not writable).

100% Python standard library (`math`, `struct`, `zlib`, `os`) — no Pillow,
no network, no assets. The picture is drawn with a small supersampling
rasterizer (scanline ellipses/polygons/rings, stamped capsules, bezier
strokes) and encoded as PNG by hand.
