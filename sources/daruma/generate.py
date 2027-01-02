#!/usr/bin/env python3
"""Draw the "daruma" Plymouth theme.

    python3 generate.py        (needs NumPy, SciPy and Pillow)

A daruma is a Japanese roly-poly doll: one eye is painted when making a wish, the other
when it comes true. This one rocks while the computer starts. Once it has started, the doll
turns red and gets its second eye. It is a solid shape, lit and then drawn with fixed grains.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parents[2] / "daruma"
CELLS, GRAIN = 500, 2               # the picture is CELLS x GRAIN pixels wide
LOOP, END = 60, 55
COLOURS = [(22, 22, 22), (255, 255, 255), (230, 36, 46)]

ease = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1))


def grains():
    """Evenly spread thresholds between 0 and 1."""
    noise = np.random.default_rng(3).random((CELLS, CELLS))
    for _ in range(6):
        noise = noise - gaussian_filter(noise, 1.3, mode="wrap")
        noise = noise.ravel().argsort().argsort().reshape(CELLS, CELLS) / CELLS ** 2
    return noise


GRAINS = grains()


def face(x, y):                     # 1 on the edge of the opening
    return ((np.abs(x) / .66) ** 2.6 + (np.abs(y - .27) / .47) ** 2.6) ** (1 / 2.6)


def solid(x, y, z):
    wide = 1 - .13 * y
    tall = np.where(y < 0, 1.16, 1.0) * y
    shape = np.sqrt((x / wide) ** 2 + (z / wide) ** 2 + tall ** 2) - 1
    return shape + .09 * ease((1.06 - face(x, y)) / .16) * (z > 0)


def turn(x, y, z, roll, yaw):
    x, y = x * np.cos(roll) - y * np.sin(roll), x * np.sin(roll) + y * np.cos(roll)
    return x * np.cos(yaw) - z * np.sin(yaw), y, x * np.sin(yaw) + z * np.cos(yaw)


def line(x, y, points, thick):
    """A brush stroke through the points, thicker in the middle."""
    near = np.full(x.shape, 9.)
    pts = np.array(points, float)
    t = np.linspace(0, 1, 24)[:, None]
    curve = (1 - t) ** 2 * pts[0] + 2 * t * (1 - t) * pts[1] + t ** 2 * pts[2]
    for (px, py), s in zip(curve, t[:, 0]):
        near = np.minimum(near, np.hypot(x - px, y - py) - thick * (.35 + .65 * np.sin(np.pi * s)))
    return near < 0


def draw(job):
    name, u, v = job
    calm = 1 - ease(v / .75)
    roll = np.float32(.17 * calm * np.sin(2 * np.pi * u))
    yaw = np.float32(.42 * calm * np.sin(2 * np.pi * u + .9))
    sy, sx = ((np.mgrid[:CELLS, :CELLS] + .5) / CELLS * 2.5 - 1.25).astype(np.float32)
    sx, sy = sx + roll * .8, -sy
    depth = np.full(sx.shape, 1.3, np.float32)
    for _ in range(30):             # walk towards the doll until it is touched
        depth -= .7 * solid(*turn(sx, sy, depth, roll, yaw))
        depth = np.maximum(depth, -1.5)
    x, y, z = turn(sx, sy, depth, roll, yaw)
    hit = np.abs(solid(x, y, z)) < .012
    e = np.float32(.01)
    at = lambda dx, dy, dz: solid(*turn(sx + dx, sy + dy, depth + dz, roll, yaw))
    normal = np.stack([at(e, 0, 0) - at(-e, 0, 0), at(0, e, 0) - at(0, -e, 0), at(0, 0, e) - at(0, 0, -e)])
    normal /= np.linalg.norm(normal, axis=0) + 1e-9
    sun = np.array([-.46, .44, .68])
    light = .17 + .88 * np.clip(np.tensordot(sun / np.linalg.norm(sun), normal, 1), 0, 1) ** 1.25

    front, side, opening = z > 0, np.abs(x), face(x, y)
    inside = front & (opening < 1)
    light = light * (1 - .8 * np.exp(-((opening - 1) / .07) ** 2) * front)
    eye = np.hypot(side - .265, y - .27)
    light = np.where(inside & (eye < .17), np.maximum(light * 1.3, .8), light)
    second = .1 * ease((v - .7) / .18)
    ink = (eye > .17) & (eye < .2) | (np.hypot(x - .255, y - .265) < .1) | (np.hypot(x + .255, y - .265) < second)
    ink |= line(side, y, [(.07, .47), (.26, .66), (.5, .44)], .05)                                # eyebrows
    ink |= line(side, y, [(.07, .05), (.24, .07), (.43, -.03)], .03)                              # moustache
    ink |= (np.hypot(side - .04, y - .13) < .018) | line(x, y, [(-.12, -.04), (0, -.1), (.12, -.04)], .022)
    light = np.where(inside & ink, 0, light)

    angle = np.degrees(np.arctan2(x, y + .58))
    petal = (angle + 36) % 72 - 36
    bloom = .2 * (.36 + .64 * np.cos(np.radians(petal * 2.5)).clip(0) ** .62 - .13 * np.exp(-(petal / 6) ** 2))
    far = np.hypot(x, y + .58)
    marks = front & ~inside & ((far < bloom) & (far > .035) | (np.abs(opening - 1.2) < .022) | (np.abs(opening - 1.33) < .022)) & ((y < .2) | (far < .2))
    red = ~inside & (y < -1.1 + 2.3 * ease((v - .05) / .7) + .05 * np.sin(x * 7 + 1)) & (v > 0)
    light = np.where(marks, np.where(red, light * 1.5 + .2, light * .06), np.where(red, light * 1.25 + .06, light))
    lit = hit & (light > GRAINS * .96 + .02)
    index = np.where(lit, np.where(red & ~marks, 2, 1), 0).astype(np.uint8)
    picture = Image.fromarray(index.repeat(GRAIN, 0).repeat(GRAIN, 1))
    picture.putpalette([c for colour in COLOURS for c in colour])
    picture.save(OUT / f"{name}.png", compress_level=6)


if __name__ == "__main__":
    jobs = [(f"throbber-{i + 1:04d}", i / LOOP, 0) for i in range(LOOP)]
    jobs += [(f"animation-{i + 1:04d}", i / LOOP, (i + 1) / END) for i in range(END)]
    with ProcessPoolExecutor() as pool:
        list(pool.map(draw, jobs))
