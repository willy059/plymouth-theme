#!/usr/bin/env python3
"""Draw the "nami" Plymouth theme.

    python3 generate.py        (needs NumPy, SciPy and Pillow)

A round sea of traditional Japanese waves (seigaiha), made of dots that never move. The
swell is only a change of their size and brightness. When the computer has started, a red
sun rises from the sea and is reflected in it.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[2] / "nami"
SIZE, LOOP, END = 1000, 60, 55
GREY, RED = 22, np.array([230, 36, 46])
SHADES = 127                        # grey to white, then as many from grey to red
MIDDLE, RADIUS = SIZE / 2, 488
SCALE, HORIZON = 100, 590           # size of one wave; height of the first row
SUN, SUN_SIZE = (500, 335), 205

ease = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1))


def scales():
    """The dots of the waves: x, y, ring (0 to 1), and the swell's delay. Lower rows hide the upper ones."""
    middles = [(MIDDLE + SCALE * (2 * k + row % 2), HORIZON + row * SCALE / 2, row) for row in range(12) for k in range(-4, 5)]
    dots = []
    for cx, cy, row in middles:
        for ring in (.97, .76, .55, .34, .12):
            count = max(int(round(2 * np.pi * ring * SCALE / 13.5)), 6)
            turn = np.arange(count) * 2 * np.pi / count + np.pi / 2
            for px, py in zip(cx + ring * SCALE * np.cos(turn), cy - ring * SCALE * np.sin(turn)):
                hidden = any(r > row and np.hypot(px - mx, py - my) < SCALE * 1.03 for mx, my, r in middles)
                if not hidden and np.hypot(px - MIDDLE, py - MIDDLE) < RADIUS:
                    dots.append((px, py, ring, cx / (SCALE * 8) + row * .17))
    return np.array(dots), np.array([m[:2] for m in middles])


sea, middles = scales()
number = np.arange(5000) + .5       # the sky: a sunflower spiral around the place of the sun
sky = np.stack([np.sin(number * 2.399963), np.cos(number * 2.399963)], 1) * 8.6 * np.sqrt(number)[:, None] + SUN
sky = sky[(np.hypot(*(sky - MIDDLE).T) < RADIUS) & (cKDTree(middles).query(sky)[0] > SCALE * 1.06) & (sky[:, 1] < HORIZON)]
spot, water = np.concatenate([sea[:, :2], sky]), np.arange(len(sea) + len(sky)) < len(sea)
far = np.hypot(*(spot - SUN).T)
rim = ease((RADIUS - np.hypot(*(spot - MIDDLE).T)) / 90)

y, x = np.mgrid[:SIZE, :SIZE] + .5
away, owner = cKDTree(spot).query(np.stack([x.ravel(), y.ravel()], 1))


def swell(u):
    light = np.zeros(len(spot))
    light[water] = .15 + .85 * (.5 + .5 * np.cos(2 * np.pi * (sea[:, 2] * .8 - u + sea[:, 3]))) ** 2
    halo = (.5 + .5 * np.cos(2 * np.pi * (far / 190 - u))) ** 3
    light[~water] = ((.035 + .11 * halo) * rim)[~water]
    return light, np.zeros(len(spot), bool)


def sunrise(u, v):
    light, red = swell(u)
    height = SUN[1] + (1 - ease(v / .85)) * (HORIZON + SUN_SIZE - SUN[1] - 60)
    inside = SUN_SIZE - np.hypot(spot[:, 0] - SUN[0], spot[:, 1] - height)
    disc = ease(inside / 10 + .5) * ~water
    light = np.where(water, light, light * (1 - ease(v)) * (1 - disc) + .8 * disc)
    path = np.abs(spot[:, 0] - MIDDLE) < 75 + .32 * (spot[:, 1] - HORIZON)
    glow = ease((v - .25) * 2.2 - (spot[:, 1] - HORIZON + 100) / 500)
    mirror = water & path & (glow > .5)
    light = np.where(mirror, np.maximum(light, .34 * ease(glow * 2 - 1)), light)
    return light, (disc > .02) | mirror


def save(name, state):
    light, red = state
    size = np.where(water, 6.2, 7.4) * np.sqrt(light)
    shade = np.clip(.22 + 1.1 * light, 0, 1) * (light > .004)
    cover = np.clip(size[owner] - away + .5, 0, 1) * shade[owner]
    index = np.round(cover * SHADES).astype(np.uint8)
    index[red[owner] & (index > 0)] += SHADES
    picture = Image.frombytes("P", (SIZE, SIZE), index.tobytes())
    ramp = np.arange(SHADES + 1)[:, None] / SHADES
    white, rouge = GREY + (255 - GREY) * ramp * [1, 1, 1], GREY + (RED - GREY) * ramp
    picture.putpalette(np.concatenate([white, rouge[1:]]).round().astype(np.uint8).tobytes())
    picture.save(OUT / f"{name}.png", compress_level=6)


if __name__ == "__main__":
    for i in range(LOOP):
        save(f"throbber-{i + 1:04d}", swell(i / LOOP))
    for i in range(END):
        save(f"animation-{i + 1:04d}", sunrise(i / LOOP, (i + 1) / END))
