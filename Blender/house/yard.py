"""
Landscaping (exported, layer Yard) and the preview lot (not exported, layer Lot): foundation beds
with boxwoods and hydrangeas, a front and a back shade tree, the paver walk with path lights, the
driveway, mailbox, back patio with dining set, grill and planters; lawn, sidewalk, curb, street.
"""

import math

from . import fixtures as fx
from . import furniture as fu
from .core import D, F0, GX0, GX1, GY0, W, Piece, place, rng

Y, LOT = "Yard", "Lot"


def bush(p, c, r, seed, mat="Bush", flowers=None):
    rr = rng(seed)
    x, y, z = c
    for i in range(6):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.0, 0.45) * r
        p.lump(mat, r * rr.uniform(0.55, 0.75), (x + d * math.cos(a), y + d * math.sin(a), z + r * rr.uniform(0.55, 0.9)),
               seed=seed * 10 + i, rough=0.28, freq=1.6, subd=3, scale=(1, 1, 0.85))
    if flowers:
        for i in range(14):
            a = rr.uniform(0, 6.28)
            el = rr.uniform(0.1, 1.2)
            fr = r * 0.95
            p.lump(flowers, rr.uniform(0.28, 0.42) * r / 1.4,
                   (x + fr * math.cos(a) * math.cos(el), y + fr * math.sin(a) * math.cos(el), z + r * 0.7 + fr * math.sin(el) * 0.7),
                   seed=seed * 31 + i, rough=0.2, freq=3.0, subd=2)


def tree(p, c, h=26.0, seed=1, subd=3):
    rr = rng(seed)
    x, y, z = c
    p.lathe("Bark", [(1.4, 0.0), (1.0, 0.8), (0.8, h * 0.35), (0.55, h * 0.6), (0.25, h * 0.8)], (x, y, z), seg=14)
    for i in range(7):
        a = rr.uniform(0, 6.28)
        zb = h * rr.uniform(0.32, 0.6)
        ln = rr.uniform(5, 8)
        tip = (x + ln * math.cos(a), y + ln * math.sin(a), z + zb + ln * 0.7)
        mid = (x + ln * 0.5 * math.cos(a), y + ln * 0.5 * math.sin(a), z + zb + ln * 0.25)
        p.tube("Bark", [(x, y, z + zb), mid, tip], 0.35, seg=8, radii=[0.45, 0.3, 0.12])
    for i in range(11):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(2.0, 7.0)
        p.lump("Tree_Leaf", rr.uniform(3.5, 5.5), (x + d * math.cos(a), y + d * math.sin(a), z + h * rr.uniform(0.62, 0.95)),
               seed=seed * 50 + i, rough=0.32, freq=1.4, subd=subd, scale=(1, 1, 0.8))


def path_light(c):
    p = Piece("LIGHT_PathLight", Y, c, 0.0, kind="Fixture", room="Yard")
    p.cyl("Metal_Black", 0.1, 1.6, seg=10)
    p.lathe("Frosted_Globe", [(0.25, 1.6), (0.3, 1.85), (0.0, 1.9)], seg=14, cap0=True)
    p.lathe("Metal_Black", [(0.0, 2.15), (0.55, 1.95), (0.5, 1.88)], seg=16)
    p.light("Path", (0, 0, 1.7), 12, fx.WARM, radius=0.15)


def build_yard():
    # foundation beds: mulch, steel edging, boxwoods alternating with hydrangeas
    beds = Piece("Yard_Beds", Y, kind="Yard")
    for x0, x1 in ((-W / 2, -6.6), (8.6, W / 2)):
        beds.box("Mulch", (x1 - x0, 4.2, 0.3), ((x0 + x1) / 2, -D / 2 - 2.1, 0.15))
        beds.box("Metal_Black", (x1 - x0, 0.06, 0.35), ((x0 + x1) / 2, -D / 2 - 4.2, 0.17))
        n = int((x1 - x0) / 3.2)
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            fl = "Hydrangea" if i % 2 else None
            bush(Piece("Bush", Y, kind="Yard"), (x, -D / 2 - 2.0, 0.2), 1.35 if fl else 1.2, 100 + i + int(x0), "Bush_Light" if fl else "Bush", fl)
    # side bed along the left wall, flowering
    beds.box("Mulch", (4.0, D - 4, 0.3), (-W / 2 - 2.0, 0, 0.15))
    for i in range(6):
        y = -D / 2 + 3 + i * (D - 6) / 5
        if abs(y + 7.0) < 3.5:
            continue  # chimney
        bush(Piece("Bush", Y, kind="Yard"), (-W / 2 - 2.2, y, 0.2), 1.3, 200 + i, "Bush", "Flower_Pink" if i % 2 else None)
    # front walk (pavers) from the porch steps to the sidewalk, with path lights
    walk = Piece("Yard_Walk", Y, kind="Yard")
    y0, y1 = -D / 2 - 9.6, -40.0
    walk.box("Pavers", (4.5, y0 - y1, 0.15), (1.0, (y0 + y1) / 2, 0.08))
    for y in (-30.0, -36.0):
        for s in (-1, 1):
            path_light((1.0 + s * 3.0, y, 0.1))
    # driveway
    drive = Piece("Yard_Driveway", Y, kind="Yard")
    gcx = (GX0 + GX1) / 2
    drive.box("Concrete", (18.0, GY0 - (-44.0), 0.12), (gcx, (GY0 - 44.0) / 2, 0.06))
    # mailbox at the curb
    mb = place("Mailbox", Y, gcx - 11.0, -41.0, 0.0, 0)
    mb.box("Wood_Walnut", (0.5, 0.5, 4.0), (0, 0, 2.0), bevel=0.04, seg=2)
    mb.box("Wood_Walnut", (0.5, 2.0, 0.4), (0, -0.4, 3.8))
    mb.softbox("Metal_Black", (1.1, 2.0, 1.1), (0, -0.4, 4.5), round_=0.35, squash=0.3)
    mb.box("Toy_Red", (0.06, 0.2, 0.9), (0.6, 0.1, 4.8))
    # trees
    tree(Piece("Tree", Y, kind="Yard"), (-50.0, -12.0, 0.0), 27.0, 3)
    tree(Piece("Tree", Y, kind="Yard"), (-38.0, 40.0, 0.0), 30.0, 7)
    # back patio (pavers) with dining set, grill, planters
    pat = Piece("Yard_Patio", Y, kind="Yard")
    pat.box("Pavers", (24.0, 14.0, 0.25), (3.0, D / 2 + 7.0, 0.12))
    fu.patio_set(place("PatioSet", Y, 6.0, D / 2 + 8.5, 0.25, 0))
    fu.grill(place("Grill", Y, 13.0, D / 2 + 3.2, 0.25, 2))
    for x, y in ((-7.5, D / 2 + 2.0), (-7.5, D / 2 + 12.5)):
        fu.planter(place("Planter", Y, x, y, 0.25, 0), "bushy", 1.3, int(x * y) % 50)
    _ = F0


def build_lot():
    lot = Piece("Lot_Ground", LOT, kind="Lot")
    lot.box("Grass", (900.0, 380.0, 0.3), (5.0, 147.0, -0.15))
    lot.box("Grass", (900.0, 400.0, 0.3), (5.0, -270.8, -0.15))
    lot.box("Concrete", (900.0, 5.0, 0.2), (5.0, -41.5, 0.05))
    lot.box("Concrete_Plain", (900.0, 0.8, 0.6), (5.0, -44.4, 0.0))
    lot.box("Asphalt", (900.0, 26.0, 0.2), (5.0, -57.8, -0.2))
    lot.box("Concrete", (900.0, 5.0, 0.2), (5.0, -73.3, 0.05))
    # a ring of distant trees so the horizon reads as a neighbourhood, not the edge of the world
    r = rng(99)
    for i in range(46):
        a = 2 * math.pi * i / 46 + r.uniform(-0.05, 0.05)
        d = r.uniform(175, 260)
        x, y = 5 + d * math.cos(a), 5 + d * math.sin(a) * 0.8
        if -75 < y < -35:
            y -= 45
        tree(Piece("FarTree", LOT, kind="Lot"), (x, y, 0.0), r.uniform(26, 40), 500 + i, subd=2)
