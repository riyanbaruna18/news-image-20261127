# One World, One Day — 27 November 2026

[![make.fun](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/riyanbaruna18/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/riyanbaruna18/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

Entry for the make.fun bounty [Sum up 27 November's world news in one image](https://make.fun/bounty/news-image-20261127) ($100 total, 50 places paid).

## The image

One globe, one red thread, one story. Six events of Friday 27 November 2026, connected in order around a polar view of the world:

1. **Wellington** — New Zealand's ruling coalition wins 65 of 130 seats in the final count, one short of a majority; the centrist Opportunity Party becomes kingmaker.
2. **Pyongyang** — North Korea temporarily suspends military aid to Russia after a diplomatic rift.
3. **Kuwait** — An Iran-blamed drone strike on a Kuwaiti military site kills two Italian technicians.
4. **Congo** — Ebola passes 12,000 confirmed cases, the fastest-growing outbreak on record.
5. **Washington** — US trading partners reject Washington's justification for new tariffs on 14 economies.
6. **Frankfurt** — EU leaders pick Spain's Pablo Hernandez de Cos as the next ECB president.

The narrative block at the bottom tells all six as a single flowing sentence.

![One World, One Day — 27 November 2026](entry.png)

## How it is made

`main.py` (Python 3.13, standard library only) draws the image from scratch — a 5x7 bitmap font, a polar-projection globe with hand-plotted continents, and a Catmull-Rom red thread — and writes `/output/entry.png`. It reads nothing, uses no network, and is fully deterministic: two runs write byte-identical files.

Run it locally:

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```
