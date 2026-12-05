# The World - 5 December 2026

A clean newspaper front page covering Saturday, 5 December 2026, led by the Cuba airspace row, with eight story cards and eight news briefs. The 1024 x 1024 image uses a restrained paper, ink, red and muted blue palette.

The entry is authored entirely in Python's standard library. It draws an original proportional bitmap font into an RGB byte buffer and encodes the PNG directly using struct and zlib. It needs no external fonts, packages, or network access, and produces identical bytes on repeated runs.

Run with Python 3:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

The image is written to `out/entry.png`. Without `MAKEFUN_OUTPUT_DIR`, the default destination is `/output/entry.png`.

[Competition page](https://make.fun/c/news-image-20261205)

![make.fun competition](https://make.fun/badge/news-image-20261205.svg)
![Entry rank](https://make.fun/badge/news-image-20261205/rezarahardian140102-blip/news-image-20261205/rank.svg)
![Entry reward](https://make.fun/badge/news-image-20261205/rezarahardian140102-blip/news-image-20261205/reward.svg)
