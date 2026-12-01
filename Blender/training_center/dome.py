"""
The entrance rotunda: a 56 m glass-and-steel dome on a glazed drum.

  drum   9 m tall glass curtain wall on the circle, steel mullions every 6 degrees, transoms,
         a 10 m opening for the main doors on the south and an open link to the Central Hall
         on the north; 16 slender columns carry the ring beam
  dome   ellipsoidal shell, 24 m rise (peak ~33 m), clad in glass, with a lamella diagrid of
         two families of spiral steel ribs crossing in diamonds, horizontal ring ribs, a heavy
         ring beam at the base and a 9 m oculus capped by a glass lantern
  canopy a cantilevered entrance canopy over the doors
"""

import math

from house.core import Piece

DRUM_H = 9.0
RISE = 24.0
OCULUS = 4.5  # radius of the open top ring


def build_dome(space):
    cx, cy, r = space.circle
    p = Piece("Rotunda_Dome", "Dome", kind="Dome")
    g = Piece("Rotunda_Glass", "Dome", kind="Dome")

    def on_circle(a, rr=r):
        return cx + rr * math.cos(a), cy + rr * math.sin(a)

    # ---------------------------------------------------------------- drum
    bays = 60
    door = math.radians(-90)  # south
    link = math.radians(90)   # north, into the Central Hall
    for i in range(bays):
        a0, a1 = 2 * math.pi * i / bays, 2 * math.pi * (i + 1) / bays
        am = (a0 + a1) / 2
        d_door = abs((am - door + math.pi) % (2 * math.pi) - math.pi)
        d_link = abs((am - link + math.pi) % (2 * math.pi) - math.pi)
        if d_link < math.radians(13):
            continue
        z0 = 3.4 if d_door < math.radians(11) else 0.0  # door bays are glazed only above the doors

        def fn(u, v, a0=a0, a1=a1, z0=z0):
            a = a0 + (a1 - a0) * u
            x, y = on_circle(a)
            return (x, y, z0 + (DRUM_H - z0) * v)
        g.sheet("Glass", fn, 2, 1, smooth=False)
        x, y = on_circle(a0)
        p.cyl("Steel_White", 0.09, DRUM_H, (x, y, 0.0), seg=8)
    for z in (0.05, 3.4, 6.2, DRUM_H):
        segs = []
        for i in range(bays * 2 + 1):
            a = 2 * math.pi * i / (bays * 2)
            if abs((a - link + math.pi) % (2 * math.pi) - math.pi) < math.radians(13):
                if len(segs) > 1:
                    p.tube("Steel_White", segs, 0.1, seg=6, cap=False)
                segs = []
                continue
            x, y = on_circle(a)
            segs.append((x, y, z))
        if len(segs) > 1:
            p.tube("Steel_White", segs, 0.1 if z < DRUM_H else 0.18, seg=6, cap=False)
    for k in range(16):  # columns just inside the glass
        a = 2 * math.pi * (k + 0.5) / 16
        if abs((a - link + math.pi) % (2 * math.pi) - math.pi) < math.radians(15):
            continue
        x, y = on_circle(a, r - 1.2)
        p.cyl("Steel_White", 0.38, DRUM_H, (x, y, 0.0), seg=16)
        p.cyl("Steel_White", 0.6, 0.3, (x, y, 0.0), seg=16)

    # ---------------------------------------------------------------- dome shell
    phi_top = math.acos(OCULUS / r)

    def shell(theta, phi, inset=0.0):
        rr = (r - inset) * math.cos(phi)
        return (cx + rr * math.cos(theta), cy + rr * math.sin(theta), DRUM_H + (RISE - inset) * math.sin(phi))

    g.sheet("Glass", lambda u, v: shell(2 * math.pi * u, phi_top * v), 120, 28)
    # ring beam + rings
    p.tube("Steel_White", [shell(2 * math.pi * k / 120, 0.0, -0.3) for k in range(121)], 0.55, seg=10, cap=False)
    for k in range(1, 7):
        phi = phi_top * k / 7
        p.tube("Steel_White", [shell(2 * math.pi * i / 120, phi, -0.08) for i in range(121)], 0.11, seg=6, cap=False)
    p.tube("Steel_White", [shell(2 * math.pi * i / 64, phi_top, -0.1) for i in range(65)], 0.4, seg=8, cap=False)
    # lamella diagrid: two families of spiral ribs
    n = 36
    twist = math.radians(110)
    for fam in (-1, 1):
        for k in range(n):
            t0 = 2 * math.pi * k / n
            pts = [shell(t0 + fam * twist * (j / 30), phi_top * (j / 30), -0.12) for j in range(31)]
            p.tube("Steel_White", pts, 0.16, seg=6, cap=False)
    # oculus lantern
    zt = DRUM_H + RISE * math.sin(phi_top)
    p.lathe("Glass", [(OCULUS + 0.2, zt), (OCULUS - 0.4, zt + 2.2), (0.0, zt + 3.2)], c=(cx, cy, 0), seg=48, cap0=False)
    for k in range(12):
        a = 2 * math.pi * k / 12
        p.tube("Steel_White", [(cx + (OCULUS + 0.2) * math.cos(a), cy + (OCULUS + 0.2) * math.sin(a), zt),
                               (cx + (OCULUS - 0.4) * math.cos(a), cy + (OCULUS - 0.4) * math.sin(a), zt + 2.2),
                               (cx, cy, zt + 3.2)], 0.1, seg=6)
    p.cyl("Steel_White", 0.15, 4.0, (cx, cy, zt + 3.0), seg=8)  # spire

    # ---------------------------------------------------------------- entrance canopy + doors
    dx, dy = on_circle(door)
    p.box("Steel_White", (16.0, 7.0, 0.45), (dx, dy - 2.5, 4.4), bevel=0.1, seg=2)
    p.box("Glass", (15.4, 6.4, 0.06), (dx, dy - 2.5, 4.68))
    for sx in (-7.4, 7.4):
        p.cyl("Steel_White", 0.22, 4.2, (dx + sx, dy - 5.6, 0.0), seg=12)
    for k in range(4):  # revolving / sliding door frames
        x = dx - 4.5 + k * 3.0
        p.box("Steel_White", (0.12, 0.3, 3.4), (x, dy, 1.7))
    p.box("Steel_White", (10.0, 0.3, 0.2), (dx, dy, 3.4))
    return p, g
