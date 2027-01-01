#!/usr/bin/env python3
"""Draw the "fuji" Plymouth theme: a cartoon of Mount Fuji and a pagoda, in comic book dots.

    python3 generate.py        (needs NumPy, OpenCV and Pillow)

The shapes are traced, and simplified, from the photo "aqZ3UAjs_M4" by Tianshu Liu on
Unsplash. Lines are rows of dots, flat tones are a regular screen of dots. No dot ever
moves: in the clouds, each one brightens and fades at random. When the computer has
started, the sun fills with red.
Positions are in a 1600x1067 version of the photo.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "fuji"
W, H = 2560, 1440      # the picture, cropped by Plymouth on smaller screens
LOOP_SIZE = 2040, 200  # the moving part, in the exact centre of the picture: the clouds
END_SIZE = 2040, 620   # and, in the last images, the sun as well
ZOOM, CY = 1.6, 500    # from the photo to the picture, and the height in its centre
GREY = 22              # background, #161616
LOOP = 60              # the engine always plays the loop in 2 seconds: keep 60
END = 60               # images played after the loop, 30 per second
RED = 226, 38, 48
SUN = 1228, 490, 180   # centre and radius
PITCH = 9              # pixels between the dots of the flat tones


def curve(*pts):
    """Smooth line through the points (Catmull-Rom)."""
    p, out = [pts[0], *pts, pts[-1]], []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.arange(12) / 12:
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out + [pts[-1]]


ROOFS = [  # ridge, then eave
    (curve((1022, 816), (965, 796), (905, 777)), curve((935, 896), (900, 890), (850, 858), (782, 789))),
    (curve((1022, 816), (1150, 811), (1265, 809)), curve((935, 896), (1020, 909), (1100, 912), (1250, 903), (1380, 894), (1450, 882), (1488, 863))),
    (curve((1028, 661), (980, 657), (935, 657)), curve((960, 711), (930, 713), (890, 705), (840, 690), (804, 673))),
    (curve((1028, 661), (1130, 660), (1255, 667)), curve((963, 698), (1000, 708), (1050, 718), (1150, 722), (1340, 719), (1400, 712), (1437, 694))),
    (curve((972, 530), (960, 534), (920, 548), (880, 557), (826, 561)), curve((972, 530), (958, 553), (930, 568), (890, 577), (850, 578), (826, 561))),
    (curve((972, 530), (1030, 517), (1120, 520), (1215, 527), (1280, 537), (1394, 545)),
     curve((972, 530), (1000, 541), (1050, 553), (1180, 560), (1300, 563), (1370, 561), (1394, 545))),
    (curve((976, 378), (955, 398), (920, 425), (880, 443), (839, 454)), curve((976, 380), (962, 412), (930, 442), (890, 463), (850, 467), (839, 454))),
    (curve((976, 378), (1005, 388), (1035, 386), (1110, 388), (1200, 402), (1368, 407)),
     curve((976, 378), (1000, 394), (1060, 408), (1160, 419), (1280, 423), (1345, 421), (1368, 407)))]
TIMBER = [
    [(976, 385), (1368, 407), (1362, 449), (1236, 449), (1178, 478), (1178, 496), (1226, 498), (1224, 522), (1028, 514), (936, 533), (932, 508), (968, 500),
     (968, 487), (846, 487), (838, 455)],
    [(972, 535), (1394, 547), (1390, 585), (1184, 592), (1184, 640), (1240, 640), (1240, 664), (1028, 661), (925, 656), (925, 625), (962, 622), (962, 594),
     (830, 594), (826, 562)],
    [(958, 700), (1437, 696), (1432, 735), (1220, 742), (1220, 770), (1268, 770), (1268, 804), (1020, 812), (908, 772), (908, 745), (950, 760)]]
SLOPES = curve((-20, 560), (60, 553), (150, 543), (250, 529), (330, 511), (400, 489), (450, 463), (488, 447), (512, 450), (535, 446), (575, 468), (625, 496),
               (690, 524), (770, 546), (870, 563), (960, 572))
PUFFS = [(304, 522, 7), (322, 517, 11), (345, 511, 16), (372, 502, 21), (402, 492, 25), (388, 472, 13), (379, 458, 7), (434, 503, 23), (464, 508, 20), (493, 503, 23),
         (519, 490, 18), (526, 476, 9), (549, 507, 21), (580, 512, 17), (607, 515, 14), (631, 518, 10), (650, 522, 6), (172, 537, 8), (186, 529, 12), (201, 537, 8)]
TREE = [([(1556, 960), (1553, 860), (1540, 790), (1522, 720), (1508, 660), (1497, 606)], 4.4, 1.6), ([(1553, 850), (1490, 800), (1462, 740), (1436, 690)], 3., 1.4),
        ([(1540, 790), (1570, 765), (1610, 750)], 2.6, 1.4), ([(1522, 720), (1482, 690), (1440, 668)], 2.4, 1.3), ([(1530, 750), (1560, 705), (1572, 655)], 2.4, 1.3),
        ([(1508, 660), (1540, 622), (1550, 585)], 2.2, 1.2), ([(1504, 640), (1470, 610), (1452, 575)], 2.2, 1.2), ([(1497, 606), (1503, 570), (1498, 535)], 1.7, 1.2),
        ([(1462, 740), (1425, 735), (1396, 722)], 2., 1.2), ([(1551, 830), (1580, 815), (1610, 812)], 2., 1.2)]


def step(a, b, v):
    return np.clip((v - a) / (b - a), 0, 1)


def blur(img, x, y=None):
    return cv2.GaussianBlur(img, (0, 0), sigmaX=x, sigmaY=y or x)


def place(pts):
    """From the photo to the picture."""
    return np.array([(x * ZOOM, (y - CY) * ZOOM + H / 2) for x, y in pts], np.float64)


def mask(*shapes):
    img = np.zeros((H, W), np.uint8)
    for pts in shapes:
        cv2.fillPoly(img, [np.int32(place(pts) * 16)], 1, cv2.LINE_8, 4)
    return img > 0


def along(pts, n):
    """n points at equal distances on the line."""
    pts = np.asarray(pts, np.float64)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, pts[:, 0]), np.interp(t, d, pts[:, 1])], 1), d[-1]


class Picture:
    """Dots, from the back to the front: each new shape hides what is behind it."""

    def __init__(self):
        self.dots = np.zeros((0, 5))                     # x, y, radius, brightness, layer
        self.layer = 0
        y, x = np.mgrid[0:H // PITCH * 2 + 2, 0:W // PITCH + 2].astype(np.float64)
        self.grid = np.stack([(x + (y % 2) / 2) * PITCH, y * PITCH * .5 * 3 ** .5 / .866], 2).reshape(-1, 2)
        self.grid = self.grid[(self.grid[:, 0] < W - 1) & (self.grid[:, 1] < H - 1)]

    def hide(self, where):
        x, y = np.clip(self.dots[:, 0].astype(int), 0, W - 1), np.clip(self.dots[:, 1].astype(int), 0, H - 1)
        self.dots = self.dots[~where[y, x]]

    def line(self, pts, r=2.2, tone=1., gap=2.6, end=None):
        """Row of dots; they shrink towards the end if its size is given."""
        pts = place(pts)
        length = along(pts, 2)[1]
        last = r if end is None else end
        n = max(2, int(round(length / (r + last + gap))) + 1)
        new = along(pts, n)[0]
        self.dots = np.vstack([self.dots, np.column_stack([new, np.linspace(r, last, n), np.full(n, tone), np.full(n, self.layer)])])

    def fill(self, where, size, tone, room=2.):
        """Screen of dots; size and tone are numbers or pictures. Keeps clear of the lines."""
        near = np.zeros((H, W), np.uint8)
        for x, y, r in self.dots[:, :3]:
            cv2.circle(near, (int(x), int(y)), int(round(r + room + 1.5)), 1, -1)
        x, y = self.grid.astype(int).T
        pick = lambda v: np.broadcast_to(np.asarray(v, np.float64), (H, W))[y, x]
        r = pick(size)
        ok = where[y, x] & (near[y, x] == 0) & (r > .45)
        self.dots = np.vstack([self.dots, np.column_stack([self.grid, r, pick(tone), np.full(len(r), self.layer)])[ok]])


def pagoda(p):
    def roof(n):
        for side in (1, 0):                              # the right side, then the left one over it
            ridge, eave = ROOFS[n + side]
            p.hide(mask([*ridge, *reversed(eave)]))
            a, _ = along(ridge, 60)
            b, _ = along(eave, 60)
            high = np.hypot(*(a - b).T).max() * ZOOM
            rows = max(3, int(high / 11))
            for i in range(1, rows):                     # tiles: rows of dots from the ridge to the eave
                t = (i / rows) ** .9
                p.line(a + (b - a) * t, 1.1 + 1. * t, (.42, .78)[side == 0], 4.4)
            p.line(ridge, 2., 1., 2.)
            p.line(eave, 3., 1., 1.8)
            p.line([(x, y + 4.4) for x, y in eave[len(eave) // 9:-len(eave) // 9]], 1.4, .55, 2.4)

    def between(a, b, t):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def storey(shape, top, floor, rails, right, left):
        """Top and floor: the left, near and right corners. Right and left: line of the beams under the roof."""
        p.hide(mask(shape))
        for (a, b), (c, d), n in ((right, top[1:], 15), (left, top[:2], 9)):        # rafters, from the eave to the wall
            for t in np.linspace(0, 1, n):
                p.line([between(a, b, t), between(c, d, t)], 1.3, .34, 3.2)
                p.line([between(a, b, t)] * 2, 2.4, .9)
        for face, bays in ((0, 2), (1, 3)):
            a, b, c, d = top[face], top[face + 1], floor[face], floor[face + 1]
            for i in range(bays):
                u, v = (i + .07) / bays, (i + .93) / bays
                bay = [between(a, b, u), between(a, b, v), between(c, d, v), between(c, d, u)]
                p.hide(mask(bay))
                if face == 1 and i == 1:                 # the door, with its slats
                    for t in np.linspace(.04, .96, 9):
                        p.line([between(bay[0], bay[1], t), between(bay[3], bay[2], t)], 1.5, .62, 2.4)
                else:                                    # white walls, the right ones in the shade
                    high = bay[3][1] - bay[0][1]
                    for t in np.linspace(.03, .97, int(high * ZOOM / 5.6)):
                        p.line([between(bay[0], bay[3], t), between(bay[1], bay[2], t)], (2.5, 1.9)[face], (1., .5)[face], (.7, 2.)[face])
            for i in range(bays + 1):                    # posts
                p.line([between(a, b, i / bays), between(c, d, i / bays)], 1.3, .5, 2.)
            p.line([between(a, b, 0), between(a, b, 1)], 1.6, .7, 2.2)
        low, high = rails                                # balcony
        p.hide(mask([*high, *reversed(low)]))
        for (a, b), (c, d), n in ((low[:2], high[:2], 9), (low[1:], high[1:], 17)):
            for t in np.linspace(0, 1, n):
                p.line([between(a, b, t), between(c, d, t)], 1.3, .6, 2.2)
        p.line([between(a, b, .5) for a, b in zip(low, high)], 1.2, .55, 2.6)
        p.line(low, 2., .95, 2.2)
        p.line(high, 2., .95, 2.2)

    def bell(x, y):
        p.line([(x, y + 3), (x, y + 7)], 1.2, .7, 1.6)
        p.line([(x - 3.4, y + 16), (x - 2.2, y + 10), (x + 2.2, y + 10), (x + 3.4, y + 16), (x - 3.4, y + 16)], 1.5, .9, 1.5)
        p.line([(x, y + 20)] * 2, 1.6, .9)

    roof(0)
    storey(TIMBER[2], [(950, 726), (1040, 742), (1205, 738)], [(950, 768), (1040, 797), (1205, 790)],
           ([(908, 772), (1020, 812), (1268, 804)], [(912, 754), (1020, 790), (1262, 784)]), ((1052, 733), (1390, 731)), ((842, 702), (945, 720)))
    roof(2)
    storey(TIMBER[1], [(962, 592), (1045, 592), (1184, 592)], [(962, 644), (1045, 648), (1184, 650)],
           ([(925, 656), (1028, 661), (1240, 664)], [(928, 638), (1030, 642), (1238, 646)]), ((1040, 569), (1360, 573)), ((852, 585), (952, 578)))
    roof(4)
    storey(TIMBER[0], [(966, 472), (1045, 450), (1176, 453)], [(966, 515), (1045, 501), (1176, 506)],
           ([(936, 534), (1028, 515), (1224, 522)], [(934, 517), (1028, 498), (1222, 505)]), ((1030, 420), (1350, 432)), ((902, 469), (962, 438)))
    roof(6)
    for x, y in ((845, 462), (1362, 418), (832, 572), (1388, 556), (812, 690), (1430, 706)):
        bell(x, y)

    # Spire: a base, nine rings, a crown and two balls
    x = 1064
    oval = lambda cy, rx, ry: [(x + rx * np.cos(a), cy + ry * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40)]
    base = [(1031, 387), (1031, 375), (1048, 366), (1054, 352), (1074, 352), (1080, 366), (1103, 369), (1103, 389)]
    p.hide(mask(base))
    p.line(base, 2.4, 1., 2.)
    p.line([(1050, 376), (1086, 378)], 1.6, .6)
    for i in range(9):
        ring = oval(338 - i * 17.5, 19.5 - i * .55, 5.6)
        p.hide(mask(ring))
        p.line(ring[:-1], 2.1, 1., 1.7)
    crown = curve((1052, 180), (1047, 150), (1051, 128), (1064, 112), (1077, 128), (1081, 150), (1076, 180))
    p.line(crown, 2., .9, 2.2)
    p.line([(x, 184), (x, 124)], 1.7, .8, 2.4)
    for side in (-1, 1):                                 # openwork of the crown
        p.line(curve((x + side * 3, 176), (x + side * 9, 160), (x + side * 4, 146), (x + side * 8, 134), (x + side * 2, 122)), 1.2, .6, 2.4)
    for i in range(8):                                   # the mast between the rings
        p.line([(x, 329 - i * 17.5 + 2.4)] * 2, 2., .7)
    for cy, r in ((102, 7.5), (86, 5.5)):
        p.line(oval(cy, r, r)[:-1], 2., 1., 1.6)
    p.line([(x, 77), (x, 70)], 2., 1., 1.)


def scene():
    p = Picture()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = xx / ZOOM, (yy - H / 2) / ZOOM + CY

    # Sun: a flat disc, its dots melting away towards the bottom
    sx, sy, sr = SUN
    p.layer = 1
    p.line([(sx + sr * np.cos(a), sy + sr * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 240)][:-1], 2.2, .75)
    p.fill(np.hypot(px - sx, py - sy) < sr - 5, 3.1 - 1.1 * step(440, 640, py), .5)
    p.layer = 0

    # Mount Fuji: snow cap with a jagged edge, and a slope shaded by the size of the dots
    body = mask([*SLOPES, (960, 720), (-20, 720)])
    p.hide(body)
    p.line(SLOPES, 2.6, 1., 2.)
    cap = [(a, b) for a, b in SLOPES if b < 500] + [(600, 505), (588, 492), (572, 512), (556, 490), (540, 515), (522, 488), (505, 512), (490, 490), (470, 515), (452, 492), (430, 510)]
    snow = mask(cap)
    for streak in ([(478, 458), (470, 474), (458, 486)], [(500, 458), (497, 480)], [(530, 458), (545, 474), (553, 488)], [(545, 462), (572, 482), (590, 496)]):
        p.line(streak, 2., .25, 3.)
    for fold in (curve((560, 530), (620, 548), (700, 566), (800, 580)), curve((470, 534), (520, 556), (600, 578)), curve((400, 534), (380, 556), (330, 578)),
                 curve((300, 540), (240, 556), (150, 570)), curve((650, 524), (730, 548), (840, 566))):
        p.line(fold, 2., .6, 3., .9)
    for rock in ([(486, 454), (482, 468)], [(512, 456), (514, 474)], [(521, 454), (530, 470)], [(560, 470), (580, 488), (600, 500)], [(466, 466), (452, 482)]):
        p.line(rock, 1.5, .3, 3.)
    p.fill(snow & body, 3., .85)
    p.fill(body & ~snow, 2.5 * (1 - step(525, 625, py)) ** .7, .36)

    # Hills, then the lights of the town
    for pts, tone in ((curve((-20, 612), (90, 596), (220, 606), (370, 622), (520, 612), (660, 604), (860, 618), (960, 612)), .5),
                      (curve((1150, 622), (1240, 614), (1330, 598), (1440, 578), (1530, 566), (1620, 552)), .6)):
        hill = mask([*pts, (pts[-1][0], 960), (pts[0][0], 960)])
        p.hide(hill)
        p.line(pts, 2., tone, 2.6)
        p.fill(hill & (py < 800), 2.1 * (1 - step(600, 690, py)) ** .8, .3)
    rng = np.random.default_rng(5)
    for row, y in enumerate((640, 646, 653, 660, 668, 677, 687, 698, 710, 723, 737, 752)):
        size = 4.3 + row * .5                            # far away roofs, fading towards the bottom
        x = -rng.uniform(0, 20)
        while x < 900:
            if rng.random() < .92 - row * .035:
                v = y + rng.uniform(-1.5, 1.5)
                p.hide(mask([(x - size, v + 3), (x - size, v), (x, v - size * .6), (x + size, v), (x + size, v + 3)]))
                p.line([(x - size, v), (x, v - size * .6), (x + size, v)], 1.25, .62 - row * .025, 2.2)
                if rng.random() < .45:                   # someone is home
                    p.line([(x, v + 1.5)] * 2, 1.5, 1. - row * .03)
            x += size * rng.uniform(2.1, 3.4)

    for y, size, tone in ((792, 15, .36), (835, 21, .46), (888, 29, .56)):
        x, tops = -20., []                               # round tree tops in the foreground
        while x < 960:
            w = size * rng.uniform(.75, 1.25)
            tops.append((x, y + rng.uniform(-.35, .35) * size, w))
            x += w * rng.uniform(1.15, 1.5)
        for i in [*range(0, len(tops), 2), *range(1, len(tops), 2)]:
            x, v, w = tops[i]
            arc = [(x + w * np.cos(a) * (1 + .05 * np.sin(a * 9)), v + w * .8 * np.sin(a) * (1 + .05 * np.sin(a * 9))) for a in np.linspace(-np.pi, 0, 40)]
            crown = mask([*arc, (x + w, v + size * 2.2), (x - w, v + size * 2.2)])
            p.hide(crown)
            p.line(arc, 1.6, tone, 2.4)
            p.fill(crown & (py < 960), 2.3 * (1 - step(v - w * .7, v + w * 1.1, py)), tone * .62, 1.)

    twig = np.random.default_rng(8)
    for pts, r, end in TREE:
        bough = curve(*pts)
        p.line(bough, r, .8, 1.8, end)
        for i in range(len(bough) // 4, len(bough) - 1, 5):      # twigs on both sides, turned to the sky
            (x, y), (u, v) = bough[i], bough[i + 1]
            a = np.arctan2(v - y, u - x) + twig.choice([-1, 1]) * twig.uniform(.5, .9)
            n = twig.uniform(14, 34)
            tip = (x + n * np.cos(a), y + n * np.sin(a) - n * .15)
            p.line([(x, y), tip], 1.3, .6, 2.6, .8)
            b = a + twig.choice([-1, 1]) * .6
            p.line([between for between in ((x + (tip[0] - x) * .55, y + (tip[1] - y) * .55),
                                            (x + (tip[0] - x) * .55 + n * .4 * np.cos(b), y + (tip[1] - y) * .55 + n * .4 * np.sin(b)))], 1.1, .5, 2.6, .8)
    pagoda(p)
    return p


def clouds(p):
    """Round puffs, and the function that lights their dots for an image of the film."""
    shape = np.zeros((H, W), np.uint8)
    for x, y, r in PUFFS:
        (u, v), = place([(x, y)])
        cv2.circle(shape, (int(u), int(v)), int(r * ZOOM), 1, -1)
    shape |= mask([(302, 530), (345, 505), (600, 507), (632, 514), (654, 530)]).astype(np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    floor = place([(0, 526)])[0, 1] + 2.5 * np.sin(xx / 31)
    floor = np.where(xx < 340, place([(0, 541)])[0, 1], floor)
    shape[yy > floor] = 0
    p.hide(cv2.dilate(shape, np.ones((9, 9))) > 0)
    before = len(p.dots)
    p.layer = 2
    edges, _ = cv2.findContours(shape, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for e in edges:
        pts = [(x / ZOOM, (y - H / 2) / ZOOM + CY) for x, y in e[:, 0]]
        p.line(pts, 2.6, 1., 1.6)
    rim = len(p.dots)
    keep, p.grid = p.grid, np.stack(np.meshgrid(np.arange(0, W - 1, 6.5), np.arange(0, H - 1, 6.5)), 2).reshape(-1, 2)
    p.grid[:, 0] += (np.round(p.grid[:, 1] / 6.5) % 2) * 3.25
    p.grid = p.grid[p.grid[:, 0] < W - 1]
    p.fill(shape > 0, 2.5, 1., 1.)
    p.grid = keep
    x, y = p.dots[before:, 0].astype(np.float32), p.dots[before:, 1].astype(np.float32)
    outline = np.arange(before, len(p.dots)) < rim
    at = lambda img, u, v: cv2.remap(img, u[None].astype(np.float32), v[None].astype(np.float32), cv2.INTER_LINEAR)[0]
    soft = blur(shape.astype(np.float32), 9)
    top = at(soft - np.roll(soft, 14, 0), x, y)          # lit from above
    calm = np.where(outline, .74, .5 + .3 * step(-.1, .25, top))
    # Each dot follows its own curve, which comes back to its start after one loop
    rng = np.random.default_rng(2)
    slow, fast = rng.random((2, len(x)))
    mix, swing = rng.uniform(0, .6, len(x)), rng.uniform(.25, .5, len(x)) * np.where(outline, .6, 1)

    def lit(n):
        t = 2 * np.pi * n / LOOP
        wave = (1 - mix) * np.sin(t + 2 * np.pi * slow) + mix * np.sin(2 * t + 2 * np.pi * fast)
        return np.clip(calm + swing * wave, .1, 1)

    return before, lit


def draw(dots, w, h, left=0, top=0, s=4):
    img = np.zeros((h * s, w * s), np.uint8)
    for x, y, r, t in dots[np.argsort(dots[:, 3]), :4]:
        cv2.circle(img, (int((x - left + .5) * s * 16), int((y - top + .5) * s * 16)), int(r * s * 16), int(255 * t), -1, cv2.LINE_AA, 4)
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)


def save(name, white, red=None):
    """Grey picture, or 256 colours if there is red: both load faster than full colours."""
    white = np.clip(white.astype(np.float32) / 255, 0, 1)
    if red is None:
        Image.fromarray((GREY + (255 - GREY) * white).round().astype(np.uint8)).save(OUT / name, optimize=True)
        return
    red = np.clip(red.astype(np.float32) / 255, 0, 1)
    greys, mixed = 168, np.array([(a, b) for a in np.linspace(0, 1, 8) for b in np.linspace(1 / 11, 1, 11)])
    table = np.vstack([np.repeat(GREY + (255 - GREY) * np.linspace(0, 1, greys)[:, None], 3, 1),
                       np.clip(GREY + (255 - GREY) * mixed[:, :1] + (np.array(RED) - GREY) * mixed[:, 1:], 0, 255)])
    index = np.where(red < 1 / 22, (white * (greys - 1)).round(), greys + (white * 7).round() * 11 + np.clip((red * 11).round() - 1, 0, 10))
    img = Image.fromarray(index.astype(np.uint8), "P")
    img.putpalette(table.round().astype(np.uint8).ravel().tolist())
    img.save(OUT / name, optimize=True)


def main():
    p = scene()
    first, lit = clouds(p)
    dots, layer = p.dots, p.dots[:, 4]
    OUT.mkdir(exist_ok=True)
    for old in [*OUT.glob("throbber-*.png"), *OUT.glob("animation-*.png")]:
        old.unlink()

    def layers(size, n, level=None):
        """The picture in white, and the red of the sun filled up to a level between 0 and 1."""
        w, h = size
        box = w, h, (W - w) // 2, (H - h) // 2
        if size not in still:
            still[size] = draw(dots[layer == 0], *box), draw(dots[layer == 1], *box)
        cloud = dots[first:].copy()
        cloud[:, 3] = lit(n)
        white = np.maximum(still[size][0], draw(cloud, *box))
        if level is None:
            return np.maximum(white, still[size][1]), None
        sun = dots[layer == 1]
        bottom, top = sun[:, 1].max(), sun[:, 1].min()
        full = step(0, .12, level * 1.12 - (bottom - sun[:, 1]) / (bottom - top))     # a soft edge, rising
        rest, red = sun.copy(), sun.copy()
        rest[:, 3] *= 1 - full
        red[:, 3] = full
        return np.maximum(white, draw(rest, *box)), draw(red, *box)

    still = {}
    save("watermark.png", layers((W, H), 0)[0])          # shown alone behind the password prompt
    for n in range(LOOP):
        save(f"throbber-{n + 1:04d}.png", layers(LOOP_SIZE, n)[0])
    for n in range(END):
        t = min(1, n / (END - 9))                        # the last images keep the sun full
        save(f"animation-{n + 1:04d}.png", *layers(END_SIZE, n, t * t * (3 - 2 * t)))
    print(len(dots), "dots,", len(dots) - first, "in the clouds,", int((layer == 1).sum()), "in the sun")


if __name__ == "__main__":
    main()
