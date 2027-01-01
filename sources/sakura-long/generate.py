#!/usr/bin/env python3
"""Draw the "sakura-long" Plymouth theme: falling blossoms as a ready-made film.

Plymouth's two-step engine loops the throbber images during the boot, then always
finishes the loop and plays the animation images: the theme keeps the screen for a
few seconds, however fast the computer starts. The engine never scales them.

generate.py            sakura-long
generate.py outline    sakura-outline, white outlines only
"""
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUTLINE = sys.argv[1:] == ["outline"]
OUT = Path(__file__).resolve().parents[2] / ("sakura-outline" if OUTLINE else "sakura-long")
W, H = 1920, 1080
BORDER = 130  # where blossoms appear and vanish
LOOP = 60  # the engine always plays the loop in 2 seconds: with more than 60, it skips some
END = 90   # images played after the loop, 30 per second
FADE = 10  # last images of the end, where everything vanishes
GREY = 22  # background, #161616
SS = 4     # drawing scale, reduced afterwards for clean edges
BLUR = (-0.17, 0.0, 0.17)  # slight motion blur, in images
FLAT = 512
LIFE = 2   # loops from the moment a blossom appears until it vanishes
# layer: paths, pixels per image, flower size, petal size, opacity
LAYERS = [(18, 2.4, 50, 28, 0.50), (15, 3.2, 78, 43, 0.78), (9, 4.0, 116, 62, 1.0)]
if OUTLINE:  # thin lines need more light
    LAYERS = [(*layer[:4], opacity) for layer, opacity in zip(LAYERS, (0.68, 0.88, 1.0))]


SIZE = 1024  # drawing size, reduced afterwards
yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
X, Y = (xx - SIZE / 2) / (SIZE / 2), (yy - SIZE / 2) / (SIZE / 2)


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def petal(u, v, tip, heart, edge, soft=0.012):
    """Petal growing along v from 0 (base) to 1 (notched tip); returns RGB and alpha."""
    vc = np.clip(v, 0, 1)
    half = 0.43 * np.maximum(np.sin(np.pi * vc ** 0.82), 0) ** 0.72 * (0.55 + 0.6 * vc)
    notch = 0.15 * np.exp(-np.abs(u) / 0.075)
    top = 1 - notch - 0.55 * np.clip(np.abs(u) - 0.10, 0, 1) ** 2
    alpha = smooth(0, soft * 2, half - np.abs(u)) * smooth(0, soft * 2, top - v) * smooth(0, 0.03, v)
    t = smooth(0.0, 0.75, vc)[..., None]
    rgb = np.array(heart) * (1 - t) + np.array(tip) * t
    rim = smooth(0.10, 0.0, np.minimum(half - np.abs(u), top - v))[..., None]
    rgb = rgb * (1 - 0.35 * rim) + np.array(edge) * 0.35 * rim
    veins = 0.0
    for k in (-0.55, -0.28, 0.0, 0.28, 0.55):
        veins = veins + np.exp(-((u - k * half * 1.1) / 0.008) ** 2)
    rgb = rgb * (1 - 0.07 * (veins * smooth(0.95, 0.3, vc))[..., None])
    return rgb, alpha


def over(base, rgb, alpha):
    a0 = base[..., 3]
    a = alpha + a0 * (1 - alpha)
    safe = np.maximum(a, 1e-6)[..., None]
    base[..., :3] = (rgb * alpha[..., None] + base[..., :3] * (a0 * (1 - alpha))[..., None]) / safe
    base[..., 3] = a


TIP, HEART, EDGE = (255, 214, 226), (238, 128, 164), (255, 240, 245)


def draw_flower():
    img = np.zeros((SIZE, SIZE, 4), np.float32)
    for i in range(5):
        a = i * 2 * math.pi / 5
        v = (X * math.sin(a) - Y * math.cos(a)) / 0.96
        u = (X * math.cos(a) + Y * math.sin(a)) / 0.96
        rgb, alpha = petal(u * 0.92, v, TIP, HEART, EDGE)
        shadow = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(14)), np.float32) / 255
        inside = img[..., 3]
        img[..., :3] *= (1 - 0.16 * shadow * inside)[..., None]
        over(img, rgb, alpha)
    r = np.hypot(X, Y)
    img[..., :3] = img[..., :3] * (1 - 0.45 * np.exp(-(r / 0.13) ** 2))[..., None] \
        + np.array((196, 54, 104)) * (0.45 * np.exp(-(r / 0.13) ** 2))[..., None]
    for i in range(15):
        a = (i + 0.5) * 2 * math.pi / 15
        length = (0.33, 0.25, 0.29)[i % 3]
        along = X * math.sin(a) - Y * math.cos(a)
        across = X * math.cos(a) + Y * math.sin(a)
        line = smooth(0.011, 0.004, np.abs(across)) * (along > 0.03) * (along < length)
        over(img, np.full(img[..., :3].shape, (226, 92, 138), np.float32), line * 0.85)
        dot = smooth(0.030, 0.020, np.hypot(along - length, across))
        over(img, np.full(img[..., :3].shape, (255, 214, 120), np.float32), dot)
    return img


def draw_petal():
    img = np.zeros((SIZE, SIZE, 4), np.float32)
    rgb, alpha = petal(X * 0.56, (0.92 - Y) / 1.84, TIP, (244, 150, 180), EDGE)
    over(img, rgb, alpha)
    return img


def draw_outline(kind, size):
    """White line of an even width on the screen, filled with the background colour."""
    width = (1.0 + size / 90 if kind == "flower" else 1.0 + size / 55) * SIZE / size
    img = np.zeros((SIZE, SIZE, 4), np.float32)
    turns = [i * 2 * math.pi / 5 for i in range(5)] if kind == "flower" else [None]
    for a in turns:
        if a is None:
            u, v = X * 0.56, (0.92 - Y) / 1.84
        else:
            v = (X * math.sin(a) - Y * math.cos(a)) / 0.96
            u = (X * math.cos(a) + Y * math.sin(a)) / 0.96 * 0.92
        inside = petal(u, v, TIP, HEART, EDGE)[1] > 0.5
        line = np.zeros_like(inside)  # inside, but less than one line width from the outside
        for reach in (width, width / 2):
            for step in range(64):
                turn = step * math.pi / 32
                line |= ~np.roll(inside, (round(reach * math.sin(turn)), round(reach * math.cos(turn))), (0, 1))
        over(img, GREY + (255 - GREY) * line[..., None], inside.astype(np.float32))
    return img


def chains():
    """Each path carries LIFE blossoms, one loop apart: few enough not to show as a line."""
    rnd = random.Random(11)
    for paths, speed, flower, small, opacity in LAYERS:
        fall = speed * LOOP * LIFE
        taken = []
        for i in range(paths):
            kind = "flower" if i % 3 == 0 else "petal"
            # Of many random places, keep the one farthest from the others.
            places = [(rnd.uniform(0.02, 0.98) * W, rnd.uniform(-0.55 * fall, H - 0.35 * fall)) for _ in range(40)]
            x, y = max(places, key=lambda a: min((math.dist(a, b) for b in taken), default=0))
            taken += [(x, y), (x, y + fall / LIFE), (x, y - fall / LIFE)]
            yield dict(kind=kind, size=flower if kind == "flower" else small, opacity=opacity, x=x, y=y, fall=fall,
                       drift=rnd.uniform(60, 190), sway=rnd.uniform(14, 34), phase=rnd.uniform(0, 6.28),
                       start=rnd.random() * LOOP, spin=rnd.uniform(0, 6.28), way=rnd.choice((-1, 1)),
                       axis=rnd.uniform(0.2, 1.4))


def stamp(canvas, flat, c, age):
    u = age / (LIFE * LOOP)
    shown = min(1, u / 0.2, (1 - u) / 0.2)
    shown = shown * shown * (3 - 2 * shown) * c["opacity"]
    seconds = age / 30
    x = c["x"] + c["drift"] * (0.5 - u) + c["sway"] * math.sin(seconds * 1.5 + c["phase"])
    y = c["y"] + c["fall"] * u
    if c["kind"] == "flower":
        spin = c["spin"] + c["way"] * seconds * 0.45
        tilt = math.radians(28) + math.radians(20) * math.sin(seconds * 1.3 + c["phase"])
    else:
        spin = c["spin"] + c["way"] * seconds * 0.9
        tilt = c["phase"] + c["way"] * seconds * 1.7
    squash = math.cos(tilt)
    squash = math.copysign(max(abs(squash), 0.13), squash)
    cs, sn = math.cos(c["axis"]), math.sin(c["axis"])
    to_axis = np.array([[cs, sn], [-sn, cs]])
    m = to_axis.T @ np.diag([1, squash]) @ to_axis \
        @ np.array([[math.cos(spin), -math.sin(spin)], [math.sin(spin), math.cos(spin)]])
    inv = np.linalg.inv(m) * FLAT / (c["size"] * SS)
    box = c["size"] + 4
    left, top = math.floor(x - box / 2), math.floor(y - box / 2)
    cx, cy = (x - left) * SS, (y - top) * SS  # exact centre, between two pixels
    coef = (inv[0, 0], inv[0, 1], FLAT / 2 - inv[0, 0] * cx - inv[0, 1] * cy,
            inv[1, 0], inv[1, 1], FLAT / 2 - inv[1, 0] * cx - inv[1, 1] * cy)
    light = 1 if OUTLINE else (0.80 + 0.20 * abs(math.cos(tilt - 0.5))) * (1.0 if squash > 0 else 0.90)
    planes = [np.asarray(p.transform((box * SS, box * SS), Image.AFFINE, coef, Image.BILINEAR).reduce(SS))
              for p in flat[c["kind"], c["size"]]]
    x0, y0, x1, y1 = max(left, 0), max(top, 0), min(left + box, W), min(top + box, H)
    if x0 >= x1 or y0 >= y1:
        return
    part = np.stack(planes, -1)[y0 - top:y1 - top, x0 - left:x1 - left] * shown
    part[..., :3] *= light
    area = canvas[y0:y1, x0:x1]
    area *= 1 - part[..., 3:4]
    area += part


def edges():
    """Blossoms appear and vanish softly at the border of the picture."""
    def ramp(n, soft):
        d = np.minimum(np.arange(n) + 0.5, n - np.arange(n) - 0.5)
        t = np.clip(d / soft, 0, 1)
        return t * t * (3 - 2 * t)
    return np.outer(ramp(H, BORDER), ramp(W, BORDER))[..., None]


def draw_image(n, flat):
    total = np.zeros((H, W, 4), np.float32)
    for shift in BLUR:
        canvas = np.zeros((H, W, 4), np.float32)
        for c in chains():
            for k in range(LIFE):
                stamp(canvas, flat, c, (n + shift + c["start"] + k * LOOP) % (LIFE * LOOP))
        total += canvas / len(BLUR)
    total *= edges()
    light, a = total[..., :3], np.clip(total[..., 3:4], 0, 1)
    images = [(f"throbber-{n + 1:04d}.png", 1.0)]
    for m in range(n, END, LOOP):  # the end goes on with the same movement
        images.append((f"animation-{m + 1:04d}.png", min(1, (END - 1 - m) / FADE)))
    for name, fade in images:
        # Opaque, on the background colour: quicker to load and to draw.
        rgb = np.clip(light * fade + GREY * (1 - a * fade), 0, 255).round().astype(np.uint8)
        Image.fromarray(rgb).save(OUT / name, compress_level=1)


def palette():
    """One set of 256 colours for the whole film, so that nothing flickers."""
    seen = [np.asarray(Image.open(OUT / f"throbber-{n:04d}.png")).reshape(-1, 3) for n in range(1, LOOP, 9)]
    seen = np.concatenate([a[(a != GREY).any(1)] for a in seen])
    seen = seen[:len(seen) // 1000 * 1000].reshape(-1, 1000, 3)
    found = Image.fromarray(seen).quantize(255, method=Image.Quantize.MEDIANCUT, kmeans=2)
    colours = Image.new("P", (1, 1))
    colours.putpalette([GREY] * 3 + found.getpalette()[:255 * 3])
    return colours


def reduce_colours(path, colours):
    """256 colours load twice as fast as 16 million."""
    Image.open(path).quantize(palette=colours, dither=Image.Dither.NONE).save(path, optimize=True)


def dialog():
    """Pieces of the password prompt."""
    def sheet(w, h):
        img = Image.new("RGBA", (w * 8, h * 8), (255, 214, 226, 0))
        return img, ImageDraw.Draw(img)

    def save(img, name):
        img.reduce(8).save(OUT / name, optimize=True)
    pink, dark = (255, 255, 255, 255) if OUTLINE else (255, 214, 226, 255), (34, 34, 34, 255)
    img, d = sheet(300, 36)
    d.rounded_rectangle((4, 4, 2395, 283), 136, fill=dark, outline=pink, width=12)
    save(img, "entry.png")
    img, d = sheet(10, 10)
    d.ellipse((4, 4, 75, 75), fill=pink)
    save(img, "bullet.png")
    img, d = sheet(28, 36)
    d.arc((44, 16, 180, 200), 180, 360, fill=pink, width=24)
    d.line((56, 104, 56, 150), fill=pink, width=24)
    d.line((168, 104, 168, 150), fill=pink, width=24)
    d.rounded_rectangle((16, 136, 207, 272), 24, fill=pink)
    save(img, "lock.png")
    img, d = sheet(24, 24)
    d.polygon([(96, 16), (176, 100), (128, 100), (128, 132), (64, 132), (64, 100), (16, 100)], fill=pink)
    d.rectangle((64, 148, 128, 172), fill=pink)
    save(img, "capslock.png")
    img, d = sheet(32, 20)
    d.rounded_rectangle((8, 8, 247, 151), 20, outline=pink, width=12)
    for row in range(2):
        for key in range(6):
            d.rectangle((36 + key * 32, 36 + row * 32, 52 + key * 32, 52 + row * 32), fill=pink)
    d.rectangle((72, 108, 184, 124), fill=pink)
    save(img, "keyboard.png")


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    flat = {}
    drawn = {} if OUTLINE else {"flower": draw_flower(), "petal": draw_petal()}
    for _, _, flower, small, _ in LAYERS:
        for kind, size in (("flower", flower), ("petal", small)):
            img = (draw_outline(kind, size) if OUTLINE else drawn[kind]).copy()
            img[..., :3] *= img[..., 3:4]  # premultiplied, so that edges stay clean
            flat[kind, size] = [Image.fromarray(img[..., n]).reduce(2) for n in range(4)]
    dialog()
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(draw_image, range(LOOP), [flat] * LOOP))
        film = sorted([*OUT.glob("throbber-*.png"), *OUT.glob("animation-*.png")])
        list(pool.map(reduce_colours, film, [palette()] * len(film)))


if __name__ == "__main__":
    main()
