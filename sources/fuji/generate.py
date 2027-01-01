#!/usr/bin/env python3
"""Animate the "fuji" Plymouth theme from picture.png.

    python3 generate.py        (needs NumPy, OpenCV and Pillow)

The picture was generated with ChatGPT from the photo "aqZ3UAjs_M4" by Tianshu Liu on
Unsplash. It is cleaned, enlarged, and cut into its separate dots. Those of the clouds
brighten and fade at random. When the computer has started, the sun and its rays turn
red, from the centre outwards. No dot ever moves.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "fuji"
W, H = 2560, 1440      # the picture, cropped by Plymouth on smaller screens
LOOP_SIZE = 2070, 270  # the moving part, in the exact centre of the picture: the clouds
END_SIZE = 2070, 600   # and, in the last images, the sun as well
GREY = 22              # background, #161616
RED = 230, 36, 46
LOOP = 60              # the engine always plays the loop in 2 seconds: keep 60
END = 60               # images played after the loop, 30 per second
SUN = 1905.5, 796.5, 26  # centre and radius of the disc
RAYS = [(1905, 997), (1966, 995), (2018, 972), (2032, 916), (2071, 900), (2109, 865), (2091, 813), (2030, 767), (2112, 668), (2066, 640), (2022, 609), (1962, 613),
        (1903, 654), (1848, 645), (1784, 606), (1809, 691), (1778, 704), (1803, 772), (1690, 802), (1719, 850), (1807, 858), (1801, 939), (1836, 993), (1813, 745)]  # their ends
CROOKED = [(1811, 656), (1815, 663), (1817, 666), (1814, 746), (1820, 750), (1827, 754), (1795, 946)]  # dots of the rays beside their line
CLOUDS = [[(255, 655), (330, 650), (372, 672), (386, 684), (384, 692), (340, 699), (284, 700), (278, 709), (262, 708), (255, 700)],
          [(390, 690), (395, 672), (440, 664), (450, 650), (520, 628), (550, 632), (596, 634), (604, 622), (640, 616), (632, 608), (580, 606), (580, 592), (625, 588),
           (648, 602), (656, 617), (668, 624), (682, 638), (712, 636), (728, 652), (752, 656), (765, 666), (780, 655), (804, 655), (825, 644), (855, 636), (880, 643),
           (910, 648), (932, 664), (952, 654), (985, 660), (1012, 666), (1040, 681), (1068, 684), (1100, 692), (1118, 702), (1165, 708), (1200, 717), (1216, 726),
           (1212, 735), (1150, 729), (1100, 724), (1000, 722), (850, 720), (780, 711), (700, 706), (600, 708), (500, 709), (410, 704)]]


def step(a, b, v):
    return np.clip((v - a) / (b - a), 0, 1)


def clean(picture):
    """Without the grain of the background, at the size of the screen; from 0 to 1."""
    zoom = 2 * W / picture.shape[1]
    big = cv2.resize(picture, (2 * W, round(picture.shape[0] * zoom)), interpolation=cv2.INTER_LANCZOS4)[:2 * H]
    v = step(62, 165, cv2.GaussianBlur(big, (0, 0), 1).astype(np.float32))
    return cv2.resize(v * v * (3 - 2 * v), (W, H), interpolation=cv2.INTER_AREA)


def separate(img):
    """Number of the dot each pixel belongs to, and the centre of the dots. Dots that touch are cut apart."""
    solid = (img > .3).astype(np.uint8)
    depth = cv2.GaussianBlur(cv2.distanceTransform(solid, cv2.DIST_L2, 5), (0, 0), .8)
    peak = ((depth >= cv2.dilate(depth, np.ones((5, 5))) - 1e-6) & (solid > 0)).astype(np.uint8)
    count, seeds, _, centre = cv2.connectedComponentsWithStats(peak, connectivity=8)
    _, label = cv2.distanceTransformWithLabels(1 - peak, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP)
    table = np.zeros(label.max() + 1, np.int32)          # OpenCV numbers them in its own order
    table[label[peak > 0]] = seeds[peak > 0]
    return table[label], centre


def rays(centre, size):
    """Dots on the rays, except the larger ones, which belong to the roofs."""
    dots, chosen = centre - SUN[:2], np.zeros(len(centre), bool)
    for end in np.array(RAYS, float) - SUN[:2]:
        reach = np.hypot(*end)
        along, off = dots @ end / reach, np.abs(dots @ (-end[1], end[0])) / reach
        chosen |= (along > SUN[2]) & (along < reach + 5) & (off < np.where(along < 130, 5, 3.6))
    far = np.hypot(*dots.T)
    chosen = (chosen & (size < 72)) | ((far > SUN[2] - 3) & (far < 42))         # beside the disc there is nothing else
    for spot in CROOKED:
        chosen[np.argmin(np.hypot(*(centre[1:] - spot).T)) + 1] = True
    return chosen


def save(name, white, red=None):
    """Grey picture, or 256 colours if there is red: both load faster than full colours."""
    if red is None:
        Image.fromarray((GREY + (255 - GREY) * white).round().astype(np.uint8)).save(OUT / name, optimize=True)
        return
    greys, mixed = 168, np.array([(a, b) for a in np.linspace(0, 1, 8) for b in np.linspace(1 / 11, 1, 11)])
    table = np.vstack([np.repeat(GREY + (255 - GREY) * np.linspace(0, 1, greys)[:, None], 3, 1),
                       np.clip(GREY + (255 - GREY) * mixed[:, :1] + (np.array(RED) - GREY) * mixed[:, 1:], 0, 255)])
    index = np.where(red < 1 / 22, (white * (greys - 1)).round(), greys + (white * 7).round() * 11 + np.clip((red * 11).round() - 1, 0, 10))
    img = Image.fromarray(index.astype(np.uint8), "P")
    img.putpalette(table.round().astype(np.uint8).ravel().tolist())
    img.save(OUT / name, optimize=True)


def main():
    img = clean(cv2.imread(str(HERE / "picture.png"), cv2.IMREAD_GRAYSCALE))
    label, centre = separate(img)
    area = np.zeros((H, W), np.uint8)
    for shape in CLOUDS:
        cv2.fillPoly(area, [np.int32(shape)], 1)
    at = np.clip(centre.round().astype(int), 0, (W - 1, H - 1))
    cloud = area[at[:, 1], at[:, 0]] > 0
    cloud[0] = False
    ray = rays(centre, np.bincount(label[img > .5], minlength=len(centre)))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    far = np.hypot(xx - SUN[0], yy - SUN[1])
    disc = far < SUN[2]
    sun = disc | (ray[label] & (far < 260))
    spread = np.where(disc, far, np.hypot(*(centre - SUN[:2]).T)[label])          # a dot turns red at once

    # Each dot follows its own curve, which comes back to its start after one loop
    rng = np.random.default_rng(3)
    slow, fast = rng.random((2, len(centre)))
    mix, swing = rng.uniform(0, .6, len(centre)), rng.uniform(.25, .45, len(centre))

    def light(n):
        t = 2 * np.pi * n / LOOP
        wave = (1 - mix) * np.sin(t + 2 * np.pi * slow) + mix * np.sin(2 * t + 2 * np.pi * fast)
        return np.where(cloud, np.clip(.62 + swing * wave, .12, 1), 1.)[label]

    OUT.mkdir(exist_ok=True)
    for old in [*OUT.glob("throbber-*.png"), *OUT.glob("animation-*.png")]:
        old.unlink()

    def centred(size):
        return slice((H - size[1]) // 2, (H + size[1]) // 2), slice((W - size[0]) // 2, (W + size[0]) // 2)

    save("watermark.png", img)                           # shown alone behind the password prompt
    for n in range(LOOP):
        save(f"throbber-{n + 1:04d}.png", (img * light(n))[centred(LOOP_SIZE)])
    for n in range(END):
        t = min(1, n / (END - 10))                       # the last images keep the sun red
        red = step(0, 14, 275 * t * (.45 + .55 * t) - spread) * sun
        now = img * light(n)
        save(f"animation-{n + 1:04d}.png", (now * (1 - red))[centred(END_SIZE)], (img * red)[centred(END_SIZE)])
    print(len(centre) - 1, "dots,", cloud.sum(), "in the clouds,", ray.sum(), "in the rays")


if __name__ == "__main__":
    main()
