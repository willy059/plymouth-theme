#!/usr/bin/env python3
"""Draw the "sakura-pulse" Plymouth theme.

    python3 generate.py        (needs NumPy, SciPy and Pillow)

The dots are placed like the seeds of a sunflower and never move. Waves shaped like a
cherry blossom travel through them by changing their size and brightness. When the
computer has started, the blossom fills with red from the centre.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[2] / "sakura-pulse"
SIZE, LOOP, END = 1000, 60, 50
GREY, RED = 22, np.array([230, 36, 46])
DOTS, RADIUS, BIGGEST, RINGS = 2600, 490, 7.6, 3
SHADES = 127        # grey to white, then as many from grey to red

ease = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1))
number = np.arange(DOTS) + .5
angle, far = number * np.pi * (3 - 5 ** .5), np.sqrt(number / DOTS)
spot = np.stack([np.sin(angle), -np.cos(angle)], 1) * far[:, None] * RADIUS + SIZE / 2
side = np.degrees((angle + np.pi / 5) % (2 * np.pi / 5) - np.pi / 5)       # from the middle of its petal
petal = .36 + .64 * np.cos(np.radians(side * 2.5)).clip(0) ** .62 - .13 * np.exp(-(side / 5.5) ** 2)
depth = far / petal                 # 0 at the centre, 1 on the outline of the blossom

y, x = np.mgrid[:SIZE, :SIZE] + .5
away, owner = cKDTree(spot).query(np.stack([x.ravel(), y.ravel()], 1))


def wave(u):
    crest = (.5 + .5 * np.cos(2 * np.pi * (depth * RINGS - u))) ** 2.2
    inside = 1 - ease((depth - .96) / .1)
    light = (.16 + .84 * crest) * inside + .10 * (1 - inside) * (1 - ease((far - .8) / .2))
    return light, np.zeros(DOTS)


def bloom(u, v):
    light, red = wave(u)
    front = -.1 + 1.25 * ease(v / .8)
    reached = ease((front - depth) / .1)
    flash = np.exp(-((depth - front) / .05) ** 2) * (depth < 1.02)
    full = np.where(depth < 1.01, .82, 0)
    light = light * (1 - reached) * (1 - ease(v * 1.4) * (depth > 1.01)) + full * reached
    stamen = depth < .13
    return np.maximum(light, flash), np.where(stamen, 0, reached)


def save(name, state):
    light, red = state
    size = BIGGEST * np.sqrt(light) * (.72 + .28 * far)
    shade = np.clip(.25 + 1.1 * light, 0, 1) * (light > .004)
    cover = np.clip(size[owner] - away + .5, 0, 1) * shade[owner]
    index = np.round(cover * SHADES).astype(np.uint8)
    index[(red[owner] > .5) & (index > 0)] += SHADES
    picture = Image.frombytes("P", (SIZE, SIZE), index.tobytes())
    ramp = np.arange(SHADES + 1)[:, None] / SHADES
    white, rouge = GREY + (255 - GREY) * ramp * [1, 1, 1], GREY + (RED - GREY) * ramp
    picture.putpalette(np.concatenate([white, rouge[1:]]).round().astype(np.uint8).tobytes())
    picture.save(OUT / f"{name}.png", compress_level=6)


if __name__ == "__main__":
    for i in range(LOOP):
        save(f"throbber-{i + 1:04d}", wave(i / LOOP))
    for i in range(END):
        save(f"animation-{i + 1:04d}", bloom(i / LOOP, (i + 1) / END))
