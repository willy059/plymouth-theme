#!/usr/bin/env python3
"""Draw the "sakura-bloom" Plymouth theme: one outlined blossom that fills with white.

Plymouth's two-step engine loops the throbber images during the boot (a soft light goes
round the petals), then plays the animation images once (the petals fill with white).
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "sakura-bloom"
SIDE = 560        # image size
RADIUS = 250      # blossom size, in pixels
LINE, GAP = 4, 7  # outline width, and space between the outline and the filling
SS = 4            # drawing scale, reduced afterwards for clean edges
LOOP = 60         # the engine always plays the loop in 2 seconds: keep 60
END = 105         # images played after the loop, 30 per second
STEP, FILL = 12, 27  # images between two petals, and to fill one petal
FADE = 10         # last images, where everything vanishes
GREY = 22         # background, #161616
GLOW = 0.20       # strength of the light during the loop


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def petal(u, v):
    """Petal growing along v from 0 (base) to 1 (notched tip)."""
    vc = np.clip(v, 0, 1)
    half = 0.43 * np.maximum(np.sin(np.pi * vc ** 0.82), 0) ** 0.72 * (0.55 + 0.6 * vc)
    top = 1 - 0.15 * np.exp(-np.abs(u) / 0.075) - 0.55 * np.clip(np.abs(u) - 0.10, 0, 1) ** 2
    return (half > np.abs(u)) & (v < top) & (v > 0)


def grow(mask, pixels):
    """Mask widened by a number of final pixels."""
    wide = mask.copy()
    for reach in (pixels * SS, pixels * SS / 2):
        for step in range(48):
            turn = step * math.pi / 24
            wide |= np.roll(mask, (round(reach * math.sin(turn)), round(reach * math.cos(turn))), (0, 1))
    return wide


def reduced(mask):
    return mask.reshape(SIDE, SS, SIDE, SS).mean((1, 3), dtype=np.float32)


def main():
    OUT.mkdir(exist_ok=True)
    for kind in ("throbber", "animation"):
        for old in OUT.glob(f"{kind}-*.png"):
            old.unlink()
    y, x = (np.mgrid[0:SIDE * SS, 0:SIDE * SS].astype(np.float32) + 0.5 - SIDE * SS / 2) / (RADIUS * SS)
    petals = []
    for i in range(5):  # clockwise from the top
        a = i * 2 * math.pi / 5
        petals.append(petal((x * math.cos(a) + y * math.sin(a)) * 0.92, x * math.sin(a) - y * math.cos(a)))
    outline, fillings = np.zeros_like(petals[0]), []
    for i, shape in enumerate(petals):
        above = petals[(i + 1) % 5]  # each petal passes under the next one
        outline |= shape & grow(~shape, LINE) & ~above
        fillings.append(reduced(shape & ~grow(~shape, LINE + GAP) & ~grow(above, GAP)))
    outline = reduced(outline)
    far = reduced(np.hypot(x, y))  # 0 in the centre, 1 at the tip of the petals

    def draw(n, end):
        white = outline.copy()
        for i, filling in enumerate(fillings):
            light = GLOW * max(0, math.cos(2 * math.pi * (n / LOOP - i / 5))) ** 2
            if end:
                done = float(smooth(0, 1, (n + 1 - i * STEP) / FILL))
                front = done * 1.15  # the white spreads from the centre outwards
                light = np.maximum(light, smooth(front, front - 0.12, far))
            white += filling * light
        white = np.clip(white, 0, 1)
        if end:
            white *= min(1, (END - 1 - n) / FADE)
        return Image.fromarray((GREY + (255 - GREY) * white).round().astype(np.uint8))

    for n in range(LOOP):
        draw(n, False).save(OUT / f"throbber-{n + 1:04d}.png", optimize=True)
    for n in range(END):
        draw(n, True).save(OUT / f"animation-{n + 1:04d}.png", optimize=True)


if __name__ == "__main__":
    main()
