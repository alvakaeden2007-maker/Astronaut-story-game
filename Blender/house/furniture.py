"""
Furniture and decor. Each function fills a Piece in its local frame: origin on the floor, front
facing -Y, back toward +Y. Functions that make several objects (beds with their duvet, curtains)
create their own pieces.
"""

import math

from mathutils import Vector
from mathutils import noise as mnoise

from . import fixtures
from .core import EXT, Piece, fpt, rng

BOOKS = ["Book_1", "Book_2", "Book_3", "Book_4", "Book_5", "Book_6"]


# ---------------------------------------------------------------------------------------------
# small parts
# ---------------------------------------------------------------------------------------------
def leg(p, mat, x, y, h, r_top=0.17, r_bot=0.1, z=0.0, seg=12):
    p.cyl(mat, r_bot, h, (x, y, z), r2=r_top, seg=seg)


def turned_leg(p, mat, x, y, h, z=0.0, r=0.22):
    p.box(mat, (2 * r + 0.08, 2 * r + 0.08, h * 0.18), (x, y, z + h - h * 0.09), bevel=0.03, seg=2)
    p.lathe(mat, [(r * 0.55, 0.0), (r * 0.7, 0.15), (r * 0.6, 0.35), (r * 0.75, h * 0.25), (r, h * 0.38),
                  (r * 0.6, h * 0.5), (r * 0.8, h * 0.62), (r * 0.65, h * 0.72), (r * 0.85, h * 0.8), (r * 0.9, h * 0.82)],
            (x, y, z), seg=14)


def shaker(p, mat, x, z, w, h, y, handle="Brass", pull="bar", vertical=True, hx=None, hz=None):
    """A shaker door/drawer front facing -Y whose back sits on plane y."""
    p.box(mat, (w - 0.05, 0.08, h - 0.05), (x, y - 0.04, z), bevel=0.015, seg=2)
    fw = min(0.32, w * 0.2, h * 0.2)
    for dx in (-1, 1):
        p.box(mat, (fw, 0.06, h - 0.05), (x + dx * (w / 2 - 0.025 - fw / 2), y - 0.11, z), bevel=0.01, seg=1)
    for dz in (-1, 1):
        p.box(mat, (w - 0.05 - 2 * fw, 0.06, fw), (x, y - 0.11, z + dz * (h / 2 - 0.025 - fw / 2)), bevel=0.01, seg=1)
    if not handle:
        return
    hx = x if hx is None else hx
    hz = z if hz is None else hz
    if pull == "knob":
        p.sphere(handle, 0.09, (hx, y - 0.25, hz), seg=10, rings=6)
        p.cyl(handle, 0.035, 0.12, (hx, y - 0.14, hz), rot=(math.pi / 2, 0, 0), seg=8)
    elif vertical:
        p.tube(handle, [(hx, y - 0.14, hz - 0.45), (hx, y - 0.3, hz - 0.4), (hx, y - 0.3, hz + 0.4),
                        (hx, y - 0.14, hz + 0.45)], 0.035, seg=8)
    else:
        p.tube(handle, [(hx - 0.45, y - 0.14, hz), (hx - 0.4, y - 0.3, hz), (hx + 0.4, y - 0.3, hz),
                        (hx + 0.45, y - 0.14, hz)], 0.035, seg=8)


def book_row(p, x0, x1, y, z, depth, max_h, seed, lean=True):
    r = rng(seed)
    x = x0
    while x < x1 - 0.3:
        bw = r.choice([0.22, 0.28, 0.32, 0.38, 0.45])
        bh = min(max_h, r.uniform(0.75, 1.25))
        if x + bw > x1:
            break
        if r.random() < 0.08:  # a gap
            x += 0.5
            continue
        p.box(r.choice(BOOKS), (bw - 0.03, depth * r.uniform(0.75, 0.95), bh), (x + bw / 2, y, z + bh / 2), bevel=0.02,
              seg=1)
        x += bw
    if lean and x < x1 - 0.9:
        p.box(r.choice(BOOKS), (0.3, depth * 0.85, min(max_h, 1.1)), (x + 0.4, y, z + 0.55), rot=(0, 0.35, 0),
              bevel=0.02, seg=1)


def pillow(p, mat, w, h, c, rot=(0, 0, 0), t=0.6):
    p.softbox(mat, (w, t, h), c, rot=rot, round_=0.55, puff=0.75, n=7)


# ---------------------------------------------------------------------------------------------
# seating
# ---------------------------------------------------------------------------------------------
def sofa(p, L=10.0, d=3.8, fabric="Fabric_Linen", pillows=("Fabric_Mustard", "Fabric_Navy"), seats=3,
         legs="Wood_Walnut"):
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, legs, sx * (L / 2 - 0.45), sy * (d / 2 - 0.4), 0.6, 0.13, 0.09)
    p.box(fabric, (L, d, 0.95), (0, 0, 1.05), bevel=0.18, seg=4)
    for s in (-1, 1):
        p.softbox(fabric, (0.95, d, 1.95), (s * (L / 2 - 0.45), 0, 1.6), round_=0.45, n=6)
    p.softbox(fabric, (L - 0.3, 0.85, 2.2), (0, d / 2 - 0.43, 2.35), round_=0.35, n=6)
    cw = (L - 1.9) / seats
    for i in range(seats):
        x = -L / 2 + 0.95 + cw * (i + 0.5)
        p.softbox(fabric, (cw - 0.04, d - 1.0, 0.75), (x, -0.42, 1.88), round_=0.4, n=6, squash=0.15)
        p.softbox(fabric, (cw - 0.06, 0.9, 1.9), (x, d / 2 - 1.15, 3.05), rot=(-0.17, 0, 0), round_=0.5, puff=0.3, n=6)
    if pillows:
        for s, m in zip((-1, 1), pillows):
            pillow(p, m, 1.6, 1.6, (s * (L / 2 - 1.55), d / 2 - 1.75, 3.0), rot=(-0.3, 0, s * 0.25))
        if seats > 2:
            pillow(p, pillows[0], 1.3, 1.3, (-L / 2 + 2.6, d / 2 - 1.95, 2.85), rot=(-0.35, 0, -0.15))


def armchair(p, fabric="Fabric_Mustard", legs="Wood_Walnut", pillow_mat=None):
    sofa(p, 4.6, 3.8, fabric, None, 1, legs)
    if pillow_mat:
        pillow(p, pillow_mat, 1.4, 1.1, (0, 0.6, 2.9), rot=(-0.3, 0, 0))


def club_chair(p, mat="Leather"):
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, "Wood_Walnut", sx * 1.7, sy * 1.5, 0.5, 0.12, 0.1)
    p.softbox(mat, (4.4, 3.8, 1.3), (0, 0, 1.1), round_=0.35)
    for s in (-1, 1):
        p.softbox(mat, (1.0, 3.6, 2.2), (s * 1.75, 0.05, 1.9), round_=0.6)
    p.softbox(mat, (4.2, 1.0, 2.7), (0, 1.45, 2.4), round_=0.55)
    p.softbox(mat, (2.5, 2.8, 0.7), (0, -0.25, 2.0), round_=0.5, squash=0.2)


def dining_chair(p, wood="Wood_Walnut", seat="Fabric_Cream"):
    for sx in (-1, 1):
        leg(p, wood, sx * 0.75, -0.7, 1.8, 0.11, 0.08)
        p.box(wood, (0.2, 0.2, 4.2), (sx * 0.75, 0.75, 2.1), rot=(-0.08, 0, 0), bevel=0.04, seg=2)
    for z in (0.5,):
        p.box(wood, (1.4, 0.1, 0.12), (0, -0.7, z))
        p.box(wood, (1.4, 0.1, 0.12), (0, 0.72, z))
    p.box(wood, (1.8, 1.8, 0.2), (0, 0, 1.75), bevel=0.05, seg=2)
    p.softbox(seat, (1.65, 1.6, 0.3), (0, -0.05, 2.0), round_=0.35, squash=0.2)
    for z in (2.9, 3.7):
        p.box(wood, (1.5, 0.16, 0.35 if z > 3 else 0.2), (0, 0.84, z), rot=(-0.08, 0, 0), bevel=0.04, seg=2)
    for x in (-0.35, 0.0, 0.35):
        p.box(wood, (0.12, 0.08, 0.75), (x, 0.82, 3.3), rot=(-0.08, 0, 0))


def stool(p, seat="Leather"):
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.tube("Metal_Black", [(sx * 0.55, sy * 0.55, 0.0), (sx * 0.35, sy * 0.35, 2.4)], 0.06, seg=8)
    pts = [(0.48 * math.cos(a), 0.48 * math.sin(a), 0.9) for a in [2 * math.pi * i / 16 for i in range(17)]]
    p.tube("Metal_Black", pts, 0.04, seg=6, cap=False)
    p.lathe("Wood_Walnut", [(0.6, 2.4), (0.62, 2.5), (0.6, 2.6)], seg=24)
    p.softbox(seat, (1.3, 1.3, 0.3), (0, 0, 2.75), round_=0.7)


def office_chair(p):
    for i in range(5):
        a = 2 * math.pi * i / 5
        c, s = math.cos(a), math.sin(a)
        p.tube("Black_Plastic", [(0, 0, 0.35), (1.0 * c, 1.0 * s, 0.25)], 0.08, seg=8)
        p.sphere("Black_Plastic", 0.14, (1.05 * c, 1.05 * s, 0.14), seg=10, rings=6)
    p.cyl("Chrome", 0.12, 1.2, (0, 0, 0.35), seg=12)
    p.box("Black_Plastic", (1.2, 1.2, 0.2), (0, 0, 1.6), bevel=0.05, seg=2)
    p.softbox("Fabric_Navy", (1.95, 1.85, 0.45), (0, 0, 1.95), round_=0.5)
    p.tube("Black_Plastic", [(0, 0.7, 1.8), (0, 1.05, 2.2), (0, 1.0, 2.9)], 0.08, seg=8)
    p.softbox("Fabric_Navy", (1.8, 0.4, 2.3), (0, 1.0, 3.6), rot=(-0.12, 0, 0), round_=0.6, puff=0.4)
    for s in (-1, 1):
        p.tube("Black_Plastic", [(s * 0.9, 0.2, 1.95), (s * 1.0, 0.1, 2.75)], 0.06, seg=8)
        p.softbox("Black_Plastic", (0.35, 1.2, 0.18), (s * 1.0, -0.1, 2.8), round_=0.6)


def bench(p, L=5.0, fabric="Fabric_Cream"):
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, "Wood_Walnut", sx * (L / 2 - 0.3), sy * 0.55, 1.4, 0.12, 0.08)
    p.box("Wood_Walnut", (L, 1.5, 0.25), (0, 0, 1.45), bevel=0.04, seg=2)
    p.softbox(fabric, (L - 0.1, 1.45, 0.5), (0, 0, 1.75), round_=0.3, squash=0.3)


# ---------------------------------------------------------------------------------------------
# tables and storage
# ---------------------------------------------------------------------------------------------
def coffee_table(p, w=5.5, d=2.8, h=1.55, mat="Wood_Walnut"):
    p.box(mat, (w, d, 0.22), (0, 0, h - 0.11), bevel=0.06, seg=3)
    p.box(mat, (w - 0.5, d - 0.5, 0.12), (0, 0, 0.45), bevel=0.03, seg=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box(mat, (0.25, 0.25, h - 0.22), (sx * (w / 2 - 0.3), sy * (d / 2 - 0.3), (h - 0.22) / 2), taper=1.15)
    p.box("Wood_Light", (2.0, 1.2, 0.08), (-1.0, 0.1, h + 0.04), bevel=0.03, seg=2)  # tray
    p.lathe("Pot_Ceramic", [(0.25, 0), (0.35, 0.3), (0.2, 0.75), (0.15, 0.95), (0.18, 1.0), (0.14, 1.0), (0.12, 0.2)],
            (-1.4, 0.1, h + 0.08), seg=16)
    p.cyl("Paper", 0.18, 0.35, (-0.6, 0.15, h + 0.08), seg=14)
    for k, m in enumerate(("Book_2", "Book_5", "Book_1")):
        p.box(m, (1.5 - k * 0.15, 1.1 - k * 0.1, 0.16), (1.3, -0.1, h + 0.08 + k * 0.16 + 0.08), rot=(0, 0, k * 0.15),
              bevel=0.02, seg=1)
    p.box("Book_6", (1.4, 1.0, 0.2), (1.2, 0.0, 0.61), rot=(0, 0, 0.1), bevel=0.02, seg=1)


def side_table(p, r=0.95, h=2.3, mat="Wood_Walnut"):
    p.cyl(mat, r, 0.15, (0, 0, h - 0.15), seg=28)
    p.lathe(mat, [(0.5, 0), (0.55, 0.06), (0.12, 0.25), (0.1, h - 0.4), (0.25, h - 0.15)], seg=18)


def console_table(p, L=5.0, d=1.4, h=2.9, mat="Wood_Walnut"):
    p.box(mat, (L, d, 0.18), (0, 0, h - 0.09), bevel=0.04, seg=2)
    p.box(mat, (L - 0.3, d - 0.3, 0.45), (0, 0, h - 0.4))
    for s in (-1, 1):
        shaker(p, mat, s * L / 4, h - 0.42, L / 2 - 0.35, 0.4, -(d - 0.3) / 2, pull="knob")
    p.box(mat, (L - 0.4, d - 0.4, 0.1), (0, 0, 0.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box(mat, (0.18, 0.18, h - 0.2), (sx * (L / 2 - 0.15), sy * (d / 2 - 0.15), (h - 0.2) / 2), taper=0.7)
    p.box("Rug_Jute", (1.2, 0.9, 0.5), (L / 2 - 0.9, 0, 0.8), bevel=0.1, seg=2)  # basket


def media_console(p, L=7.0, d=1.6, h=2.0):
    p.box("Wood_Light", (L, d, h - 0.5), (0, 0, 0.5 + (h - 0.5) / 2), bevel=0.04, seg=2)
    for i in range(4):
        x = -L / 2 + L * (i + 0.5) / 4
        shaker(p, "Wood_Light", x, 0.5 + (h - 0.5) / 2, L / 4 - 0.1, h - 0.7, -d / 2, handle="Metal_Black", pull="knob")
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, "Metal_Black", sx * (L / 2 - 0.3), sy * (d / 2 - 0.25), 0.5, 0.06, 0.06)


def tv(p, w=6.0):
    """Wall-mounted: back at y=0."""
    h = w * 0.5625
    p.box("Black_Plastic", (w, 0.22, h), (0, -0.16, 0), bevel=0.04, seg=2)
    p.box("Screen", (w - 0.12, 0.02, h - 0.12), (0, -0.28, 0))
    p.box("Black_Plastic", (1.2, 0.1, 1.0), (0, -0.05, 0))


def bookshelf(p, w=4.0, h=7.5, d=1.3, shelves=5, mat="Wood_Walnut", seed=1, decor=True):
    for s in (-1, 1):
        p.box(mat, (0.2, d, h), (s * (w / 2 - 0.1), 0, h / 2), bevel=0.02, seg=2)
    p.box(mat, (w, 0.1, h), (0, d / 2 - 0.05, h / 2))
    p.box(mat, (w + 0.15, d + 0.1, 0.18), (0, -0.02, h - 0.09), bevel=0.03, seg=2)
    p.box(mat, (w - 0.4, 0.1, 0.4), (0, -d / 2 + 0.05, 0.2))
    step = (h - 0.6) / shelves
    r = rng(seed)
    for i in range(shelves):
        z = 0.4 + i * step
        p.box(mat, (w - 0.4, d - 0.1, 0.12), (0, 0.0, z), bevel=0.01, seg=1)
        zt = z + 0.06
        if decor and i in (1, 3) and w > 3:
            book_row(p, -w / 2 + 0.25, 0.2, -0.05, zt, d - 0.2, step - 0.25, seed + i)
            if i == 1:
                p.lathe("Pot_Ceramic", [(0.2, 0), (0.32, 0.4), (0.15, 0.9), (0.18, 1.0), (0.14, 1.0), (0.12, 0.2)],
                        (w / 2 - 0.6, -0.1, zt), seg=16)
            else:
                art(p, 0.9, 1.1, "Art_Sea", (w / 2 - 0.75, 0.2, zt + 0.6), tilt=-0.15, frame="Brass")
        else:
            book_row(p, -w / 2 + 0.25, w / 2 - 0.25, -0.05, zt, d - 0.2, step - 0.25, seed + i * 7)
        _ = r


def dresser(p, L=6.0, h=3.6, d=2.0, mat="Wood_Walnut", rows=3):
    p.box(mat, (L, d, 0.2), (0, 0, h - 0.1), bevel=0.04, seg=2)
    p.box(mat, (L - 0.1, d - 0.1, h - 0.7), (0, 0.05, 0.5 + (h - 0.7) / 2))
    dh = (h - 0.75) / rows
    for r_ in range(rows):
        z = 0.55 + dh * (r_ + 0.5)
        for c in (-1, 1):
            shaker(p, mat, c * L / 4, z, L / 2 - 0.12, dh - 0.1, -d / 2 + 0.05, pull="bar", vertical=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, mat, sx * (L / 2 - 0.25), sy * (d / 2 - 0.25), 0.5, 0.12, 0.08)


def nightstand(p, s=2.0, h=2.3, mat="Wood_Walnut"):
    p.box(mat, (s, s * 0.85, 0.12), (0, 0, h - 0.06), bevel=0.03, seg=2)
    p.box(mat, (s - 0.1, s * 0.85 - 0.1, h - 0.6), (0, 0.05, 0.45 + (h - 0.6) / 2))
    for k in range(2):
        shaker(p, mat, 0, 0.5 + (h - 0.6) * (k + 0.5) / 2, s - 0.2, (h - 0.6) / 2 - 0.08, -s * 0.85 / 2 + 0.05,
               pull="knob")
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, mat, sx * (s / 2 - 0.18), sy * (s * 0.85 / 2 - 0.18), 0.45, 0.1, 0.07)


def wardrobe(p, w=5.0, h=8.6, d=2.2, mat="Wood_Walnut"):
    p.box(mat, (w, d, h - 0.6), (0, 0, 0.4 + (h - 0.6) / 2))
    p.box(mat, (w + 0.3, d + 0.2, 0.3), (0, -0.05, h - 0.05), bevel=0.06, seg=2)
    for s in (-1, 1):
        shaker(p, mat, s * w / 4, 0.45 + (h - 0.7) / 2, w / 2 - 0.08, h - 0.8, -d / 2, hx=s * 0.25, hz=h * 0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, mat, sx * (w / 2 - 0.25), sy * (d / 2 - 0.25), 0.45, 0.13, 0.09)


def file_cabinet(p):
    p.box("Wood_Walnut", (1.8, 2.2, 2.6), (0, 0, 1.3), bevel=0.03, seg=2)
    for k in range(2):
        shaker(p, "Wood_Walnut", 0, 0.65 + k * 1.25, 1.7, 1.15, -1.1, pull="bar", vertical=False)


# ---------------------------------------------------------------------------------------------
# decor
# ---------------------------------------------------------------------------------------------
def art(p, w, h, mat, c=(0, 0, 0), tilt=0.0, frame="Wood_Walnut", matte=True):
    """A framed picture whose back is at c (y), facing -Y."""
    x, y, z = c
    fw = 0.18
    rot = (tilt, 0, 0)
    for dz in (-1, 1):
        p.box(frame, (w + 2 * fw, 0.16, fw), (x, y - 0.08, z + dz * (h / 2 + fw / 2)), rot=rot, bevel=0.03, seg=2)
    for dx in (-1, 1):
        p.box(frame, (fw, 0.16, h), (x + dx * (w / 2 + fw / 2), y - 0.08, z), rot=rot, bevel=0.03, seg=2)
    if matte:
        p.box("Paper", (w, 0.04, h), (x, y - 0.05, z), rot=rot)
        p.box(mat, (w * 0.75, 0.04, h * 0.75), (x, y - 0.075, z), rot=rot)
    else:
        p.box(mat, (w, 0.04, h), (x, y - 0.06, z), rot=rot)


def wall_art(layer, face, u, z, w, h, mat, surface, room, frame="Wood_Walnut", matte=True):
    """Hang art on a wall. face sign points INTO the room; surface = distance of the wall surface."""
    axis, plane, sign = face
    pos = fpt(face, u, z, surface)
    ox, oy = (0.0, float(sign)) if axis == "y" else (float(sign), 0.0)
    p = Piece("Art", layer, pos, math.atan2(oy, ox) + math.pi / 2, kind="Decor", room=room)
    art(p, w, h, mat, (0, 0, 0), frame=frame, matte=matte)
    return p


def wall_mirror(layer, face, u, z, w, h, surface, room, frame="Brass", rounded=False):
    axis, plane, sign = face
    pos = fpt(face, u, z, surface)
    ox, oy = (0.0, float(sign)) if axis == "y" else (float(sign), 0.0)
    p = Piece("Mirror", layer, pos, math.atan2(oy, ox) + math.pi / 2, kind="Decor", room=room)
    if rounded:
        p.lathe(frame, [(w / 2, 0.0), (w / 2 + 0.15, 0.06), (w / 2 + 0.15, 0.14), (w / 2, 0.2)], seg=40,
                rot=(math.pi / 2, 0, 0), scale=(1, h / w))
        p.cyl("Mirror", w / 2, 0.1, (0, 0.0, 0), rot=(math.pi / 2, 0, 0), scale=(1, h / w), seg=40)
    else:
        art(p, w, h, "Mirror", (0, 0, 0), frame=frame, matte=False)
    return p


def rug(p, w, d, mat, rnd=False):
    if rnd:
        p.cyl(mat, w / 2, 0.06, seg=48)
    else:
        p.box(mat, (w, d, 0.06), (0, 0, 0.03), bevel=0.03, seg=2)
        for s in (-1, 1):  # fringe
            n = int(w / 0.12)
            for i in range(n):
                p.box("Paper", (0.04, 0.35, 0.03), (-w / 2 + (i + 0.5) * w / n, s * (d / 2 + 0.17), 0.02))


def leaf(p, mat, base, yaw, pitch, length, width, droop=0.6, fold=0.25, n=6, shape=0.8):
    side = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    pos = Vector(base)
    rows = []
    for i in range(n + 1):
        t = i / n
        a = pitch - droop * t * t
        d = Vector((math.cos(yaw) * math.cos(a), math.sin(yaw) * math.cos(a), math.sin(a)))
        wt = width * (math.sin(math.pi * min(t * 1.08, 1.0)) ** shape) * 0.5
        up = d.cross(side).normalized()
        rows.append((pos - side * wt - up * fold * wt, pos.copy(), pos + side * wt - up * fold * wt))
        pos = pos + d * (length / n)

    def fn(u, v):
        i = round(v * n)
        k = round(u * 2)
        return rows[i][k]
    p.sheet(mat, fn, 2, n)


def plant(p, kind="fiddle", s=1.0, seed=3, pot="Pot_Ceramic"):
    r = rng(seed)
    ph = 1.6 * s
    p.lathe(pot, [(0.55 * s, 0.0), (0.62 * s, 0.08 * s), (0.75 * s, ph), (0.8 * s, ph), (0.8 * s, ph + 0.06),
                  (0.7 * s, ph + 0.06), (0.65 * s, ph - 0.2)], seg=28, cap1=True)
    p.cyl("Soil", 0.68 * s, 0.05, (0, 0, ph - 0.22), seg=24)
    top = ph - 0.2
    if kind == "fiddle":
        h = 4.2 * s
        p.tube("Bark", [(0, 0, top), (0.1 * s, 0.05, top + h * 0.5), (-0.05, 0.1 * s, top + h * 0.85)], 0.08 * s, seg=8)
        for i in range(16):
            t = 0.35 + 0.65 * i / 15
            base = (0.1 * s * t - 0.05 * t * t, 0.08 * s * t, top + h * t * 0.85)
            leaf(p, "Leaf_Plant", base, r.uniform(0, 6.28), r.uniform(0.1, 0.7), r.uniform(0.9, 1.3) * s,
                 r.uniform(0.6, 0.85) * s, droop=0.5, fold=0.2, shape=0.5)
    elif kind == "snake":
        for i in range(13):
            a = r.uniform(0, 6.28)
            rr = r.uniform(0.05, 0.4) * s
            leaf(p, r.choice(["Leaf_Plant", "Leaf_Light"]), (rr * math.cos(a), rr * math.sin(a), top), a,
                 r.uniform(1.3, 1.5), r.uniform(2.0, 3.6) * s, r.uniform(0.25, 0.4) * s, droop=0.15, fold=0.5,
                 shape=0.4)
    else:  # trailing / bushy (pothos, fern)
        for i in range(34):
            a = r.uniform(0, 6.28)
            leaf(p, r.choice(["Leaf_Plant", "Leaf_Light"]), (0.15 * math.cos(a), 0.15 * math.sin(a), top + 0.1), a,
                 r.uniform(0.5, 1.1), r.uniform(1.0, 1.8) * s, r.uniform(0.35, 0.55) * s, droop=2.2, fold=0.3, n=7)


def vase_flowers(p, c, s=1.0, seed=5):
    r = rng(seed)
    x, y, z = c
    p.lathe("Glass", [(0.25 * s, 0), (0.3 * s, 0.3 * s), (0.18 * s, 0.9 * s), (0.22 * s, 1.1 * s), (0.18 * s, 1.1 * s),
                      (0.14 * s, 0.9 * s), (0.25 * s, 0.32 * s), (0.2 * s, 0.05)], (x, y, z), seg=18)
    p.cyl("Water", 0.24 * s, 0.6 * s, (x, y, z + 0.05), seg=14)
    for i in range(9):
        a = r.uniform(0, 6.28)
        tip = (x + 0.6 * s * math.cos(a) * r.random(), y + 0.6 * s * math.sin(a) * r.random(), z + r.uniform(1.8, 2.4) * s)
        p.tube("Leaf_Light", [(x, y, z + 0.4 * s), tip], 0.02, seg=5)
        p.sphere(r.choice(["Flower_Pink", "Hydrangea", "Paper"]), 0.2 * s, tip, seg=10, rings=6)


def fruit_bowl(p, c, s=1.0, seed=9):
    r = rng(seed)
    x, y, z = c
    p.lathe("Pot_Ceramic", [(0.3 * s, 0), (0.75 * s, 0.4 * s), (0.85 * s, 0.45 * s), (0.75 * s, 0.42 * s),
                            (0.25 * s, 0.08 * s)], (x, y, z), seg=28)
    for i in range(6):
        a = 2 * math.pi * i / 6 + r.random()
        m = r.choice(["Fruit_Red", "Fruit_Yellow", "Fruit_Green"])
        p.sphere(m, 0.22 * s, (x + 0.35 * s * math.cos(a), y + 0.35 * s * math.sin(a), z + 0.4 * s + 0.05 * i % 2),
                 seg=12, rings=8)


def candles(p, c):
    x, y, z = c
    for i, (dx, hh) in enumerate(((0, 0.9), (0.35, 0.6), (-0.3, 0.45))):
        p.lathe("Brass", [(0.18, 0), (0.18, 0.05), (0.06, 0.15), (0.1, 0.2)], (x + dx, y, z), seg=12)
        p.cyl("Paper", 0.09, hh, (x + dx, y, z + 0.2), seg=12)


def clock(p, r=0.8):
    p.cyl("Wood_Walnut", r, 0.15, rot=(math.pi / 2, 0, 0), seg=36)
    p.cyl("Paper", r - 0.1, 0.03, (0, -0.15, 0), rot=(math.pi / 2, 0, 0), seg=36)
    for i in range(12):
        a = 2 * math.pi * i / 12
        p.box("Black_Plastic", (0.05, 0.02, 0.15), ((r - 0.22) * math.cos(a), -0.19, (r - 0.22) * math.sin(a)),
              rot=(0, -a + math.pi / 2, 0))
    p.box("Black_Plastic", (0.05, 0.02, 0.45), (0.1, -0.2, 0.15), rot=(0, -0.6, 0))
    p.box("Black_Plastic", (0.04, 0.02, 0.6), (-0.15, -0.21, 0.2), rot=(0, 0.8, 0))


# ---------------------------------------------------------------------------------------------
# living room fireplace (a chimney breast with a real recessed firebox and a fire)
# ---------------------------------------------------------------------------------------------
def fireplace(p, paint, ceil_h, bw=8.0, bd=2.2):
    """Back against +Y at y=0, breast projects to y=-bd, floor at z=0, up to ceil_h."""
    ow, oh, od = 3.8, 3.2, 1.6  # firebox opening
    fy = -bd
    # breast with the opening carved out
    p.box(paint, ((bw - ow) / 2, bd, ceil_h), (-(bw + ow) / 4, -bd / 2, ceil_h / 2))
    p.box(paint, ((bw - ow) / 2, bd, ceil_h), ((bw + ow) / 4, -bd / 2, ceil_h / 2))
    p.box(paint, (ow, bd, ceil_h - oh - 0.25), (0, -bd / 2, oh + 0.25 + (ceil_h - oh - 0.25) / 2))
    p.box(paint, (ow, bd - od, oh + 0.25), (0, -(bd - od) / 2, (oh + 0.25) / 2))
    # firebox: firebrick back + splayed sides, sooty floor and lintel
    p.box("Firebrick", (ow - 0.6, 0.2, oh), (0, fy + od - 0.1, 0.25 + oh / 2))
    for s in (-1, 1):
        p.box("Firebrick", (0.2, od, oh), (s * (ow / 2 - 0.35), fy + od / 2, 0.25 + oh / 2), rot=(0, 0, s * 0.25))
    p.box("Soot", (ow, od, 0.25), (0, fy + od / 2, 0.125))
    p.box("Soot", (ow, od, 0.2), (0, fy + od / 2, 0.25 + oh + 0.1))
    # marble surround, painted mantel with pilasters and a crown shelf
    sw = 0.9
    for s in (-1, 1):
        p.box("Marble", (sw, 0.1, oh + sw), (s * (ow / 2 + sw / 2), fy - 0.05, (oh + sw + 0.25) / 2 + 0.05))
        p.box("Trim", (0.7, 0.35, oh + sw + 0.5), (s * (ow / 2 + sw + 0.35), fy - 0.17, (oh + sw + 0.5) / 2), bevel=0.04,
              seg=2)
        p.box("Trim", (0.9, 0.45, 0.4), (s * (ow / 2 + sw + 0.35), fy - 0.2, 0.2), bevel=0.04, seg=2)
    p.box("Marble", (ow + 2 * sw, 0.1, sw), (0, fy - 0.05, oh + 0.25 + sw / 2))
    zt = oh + sw + 0.5
    p.box("Trim", (ow + 2 * sw + 1.4, 0.35, 0.9), (0, fy - 0.17, zt + 0.45), bevel=0.03, seg=2)
    p.box("Trim", (ow + 2 * sw + 1.7, 0.6, 0.18), (0, fy - 0.3, zt + 0.99), bevel=0.05, seg=2)
    p.box("Trim", (ow + 2 * sw + 2.2, 1.1, 0.22), (0, fy - 0.5, zt + 1.18), bevel=0.06, seg=3)
    p.box("Marble", (ow + 2 * sw + 2.6, 2.4, 0.22), (0, fy - 1.15, 0.11), bevel=0.04, seg=2)  # hearth
    # grate, logs, embers, flames
    gx, gy = 0, fy + od * 0.55
    for s in (-1, 1):
        p.tube("Metal_Black", [(s * 1.1, gy - 0.5, 0.25), (s * 1.1, gy - 0.6, 0.65), (s * 1.1, gy + 0.4, 0.6),
                               (s * 1.1, gy + 0.5, 0.95)], 0.06, seg=6)
    for k in range(5):
        p.tube("Metal_Black", [(-1.2, gy - 0.45 + k * 0.22, 0.62), (1.2, gy - 0.45 + k * 0.22, 0.62)], 0.04, seg=6)
    for i, (x0, y0, z0, x1, y1, z1, r) in enumerate([(-1.4, gy - 0.3, 0.85, 1.3, gy - 0.15, 0.8, 0.22),
                                                      (-1.2, gy + 0.25, 0.85, 1.4, gy + 0.3, 0.9, 0.24),
                                                      (-0.9, gy - 0.1, 1.25, 1.0, gy + 0.2, 1.15, 0.19)]):
        p.tube("Bark", [(x0, y0, z0), (x1, y1, z1)], r, seg=10)
        p.cyl("Log_End", r * 0.95, 0.03, (x0 - 0.02, y0, z0), rot=(0, -math.pi / 2, 0), seg=10)
    p.lump("Ember", 0.9, (gx, gy, 0.55), seed=4, rough=0.25, scale=(1.2, 0.55, 0.2))
    r = rng(17)
    for i in range(7):
        x = r.uniform(-1.0, 1.0)
        h = r.uniform(1.0, 2.0) * (1.2 - abs(x) * 0.5)
        w = r.uniform(0.25, 0.4)
        lean = r.uniform(-0.25, 0.25)
        prof = [(0.0, 0.0), (w * 0.8, h * 0.1), (w, h * 0.3), (w * 0.7, h * 0.6), (w * 0.3, h * 0.85), (0.01, h)]
        f = p.lathe("Flame", prof, (x, gy + r.uniform(-0.2, 0.2), 0.95), seg=10, scale=(1, 0.6), cap0=False, cap1=False)
        for v in {v for face in f for v in face.verts}:
            tz = (v.co.z - 0.95) / h
            v.co.x += lean * tz * tz * h * 0.5
    p.light("Fire", (0, gy - 0.2, 1.6), 260, (1.0, 0.45, 0.12), radius=0.6)
    p.light("FireGlow", (0, gy - 1.2, 1.0), 90, (1.0, 0.5, 0.15), radius=0.8)
    # screen
    for s in (-1, 1):
        p.box("Metal_Black", (1.3, 0.05, 2.4), (s * 1.15, fy - 0.75, 1.42), rot=(0, 0, s * 0.35))
    p.box("Metal_Black", (1.6, 0.05, 2.6), (0, fy - 0.85, 1.52))


# ---------------------------------------------------------------------------------------------
# dining
# ---------------------------------------------------------------------------------------------
def dining_table(p, L=9.0, Wd=4.2, h=2.9, mat="Wood_Walnut"):
    p.box(mat, (L, Wd, 0.25), (0, 0, h - 0.125), bevel=0.06, seg=3)
    for s in (-1, 1):
        p.box(mat, (L - 1.2, 0.15, 0.6), (0, s * (Wd / 2 - 0.5), h - 0.55))
        p.box(mat, (0.15, Wd - 1.0, 0.6), (s * (L / 2 - 0.6), 0, h - 0.55))
    for sx in (-1, 1):
        for sy in (-1, 1):
            turned_leg(p, mat, sx * (L / 2 - 0.6), sy * (Wd / 2 - 0.5), h - 0.25, r=0.24)
    p.box("Fabric_Cream", (L * 0.7, 1.4, 0.03), (0, 0, h + 0.015))  # runner
    fruit_bowl(p, (0, 0, h + 0.03), 1.0)
    candles(p, (-2.2, 0.0, h + 0.03))
    candles(p, (2.2, 0.0, h + 0.03))


def buffet(p, L=7.0, h=3.0, d=1.8, mat="Wood_Walnut"):
    p.box(mat, (L, d, 0.18), (0, 0, h - 0.09), bevel=0.05, seg=2)
    p.box(mat, (L - 0.1, d - 0.1, h - 0.7), (0, 0.05, 0.5 + (h - 0.7) / 2))
    for i in range(4):
        x = -L / 2 + L * (i + 0.5) / 4
        shaker(p, mat, x, 0.52 + (h - 0.75) / 2, L / 4 - 0.1, h - 0.8, -d / 2 + 0.05,
               hx=x + (0.6 if i % 2 == 0 else -0.6) * (L / 4 - 0.6) / 1.4, hz=h * 0.6, pull="knob")
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, mat, sx * (L / 2 - 0.3), sy * (d / 2 - 0.3), 0.5, 0.13, 0.09)


# ---------------------------------------------------------------------------------------------
# kitchen
# ---------------------------------------------------------------------------------------------
def base_cabinets(p, L, d=2.3, h=3.6, mat="Cabinet", top="Marble", sink_at=None, skip=()):
    """Run of base cabinets (doors + top drawers) with a stone top. sink_at = x of a farmhouse sink."""
    p.box("Black_Plastic", (L - 0.1, d - 0.4, 0.45), (0, 0.15, 0.225))
    p.box(mat, (L, d - 0.1, h - 0.6), (0, 0.05, 0.45 + (h - 0.6 - 0.15) / 2))
    n = max(1, round(L / 2.2))
    cw = L / n
    for i in range(n):
        x = -L / 2 + cw * (i + 0.5)
        if sink_at is not None and abs(x - sink_at) < cw * 0.6:
            continue
        if any(abs(x - s) < cw * 0.6 for s in skip):
            continue
        shaker(p, mat, x, h - 0.95, cw - 0.08, 0.7, -d / 2, pull="bar", vertical=False)
        shaker(p, mat, x, 0.45 + (h - 1.4) / 2, cw - 0.08, h - 1.5, -d / 2, hx=x + cw * 0.3, hz=h - 1.6)
    # top, with a hole for the sink
    tz = h + 0.12
    if sink_at is None:
        p.box(top, (L, d + 0.15, 0.24), (0, -0.07, tz), bevel=0.03, seg=2)
    else:
        sw = 3.0
        for a, b in ((-L / 2, sink_at - sw / 2), (sink_at + sw / 2, L / 2)):
            if b - a > 0.01:
                p.box(top, (b - a, d + 0.15, 0.24), ((a + b) / 2, -0.07, tz), bevel=0.03, seg=2)
        p.box(top, (sw, 0.5, 0.24), (sink_at, d / 2 - 0.3, tz))
        # farmhouse sink: porcelain apron + basin, bridge faucet
        p.basin("Porcelain", (sw - 0.1, d - 0.4, 1.6), (sink_at, -0.2, h - 0.6), rim=0.18, depth=1.2, bevel=0.1, taper=0.95)
        fx, fy = sink_at, d / 2 - 0.45
        p.cyl("Chrome", 0.12, 0.3, (fx, fy, tz + 0.12), seg=14)
        p.tube("Chrome", [(fx, fy, tz + 0.4), (fx, fy, tz + 1.6), (fx, fy - 0.3, tz + 1.95), (fx, fy - 0.8, tz + 1.8),
                          (fx, fy - 0.9, tz + 1.5)], 0.07, seg=10)
        for s in (-1, 1):
            p.cyl("Chrome", 0.08, 0.25, (fx + s * 0.7, fy, tz + 0.12), seg=10)
            p.box("Chrome", (0.08, 0.45, 0.06), (fx + s * 0.7, fy - 0.15, tz + 0.42), rot=(0.2, 0, 0))


def dishwasher(p, w=2.2, h=3.6, d=2.3):
    p.box("Stainless", (w - 0.05, 0.1, h - 0.6), (0, -d / 2 + 0.05, 0.45 + (h - 0.6) / 2), bevel=0.03, seg=2)
    p.tube("Stainless", [(-w / 2 + 0.3, -d / 2 - 0.02, h - 0.4), (-w / 2 + 0.3, -d / 2 - 0.2, h - 0.4),
                         (w / 2 - 0.3, -d / 2 - 0.2, h - 0.4), (w / 2 - 0.3, -d / 2 - 0.02, h - 0.4)], 0.04, seg=8)
    p.box("Black_Plastic", (w - 0.1, 0.05, 0.25), (0, -d / 2, h - 0.15 - 0.12))


def range_stove(p, w=3.0, h=3.6, d=2.4):
    p.box("Stainless", (w, d, h - 0.2), (0, 0, (h - 0.2) / 2 + 0.05), bevel=0.04, seg=2)
    p.box("Black_Plastic", (w - 0.1, d - 0.2, 0.08), (0, 0.05, h - 0.1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * w / 4, sy * d / 4
            p.cyl("Metal_Black", 0.28, 0.1, (cx, cy, h - 0.06), seg=16)
            p.cyl("Metal_Black", 0.12, 0.12, (cx, cy, h - 0.02), seg=12)
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                p.tube("Metal_Black", [(cx, cy, h + 0.1), (cx + 0.55 * math.cos(a), cy + 0.55 * math.sin(a), h + 0.1)],
                       0.035, seg=5)
    p.box("Stainless", (w, 0.3, 0.7), (0, d / 2 - 0.15, h + 0.3), bevel=0.04, seg=2)  # back guard
    p.box("Stainless", (w - 0.2, 0.08, 0.5), (0, -d / 2, h - 0.5))
    for i in range(5):
        x = -w / 2 + 0.45 + i * (w - 0.9) / 4
        p.cyl("Black_Plastic", 0.11, 0.18, (x, -d / 2, h - 0.5), rot=(math.pi / 2, 0, 0), seg=12)
    oz = (h - 1.0) / 2 + 0.25
    p.box("Stainless", (w - 0.1, 0.1, h - 1.4), (0, -d / 2 - 0.03, oz), bevel=0.03, seg=2)
    p.box("Screen", (w - 1.0, 0.05, h - 2.4), (0, -d / 2 - 0.08, oz + 0.1))
    p.tube("Stainless", [(-w / 2 + 0.3, -d / 2 - 0.05, oz + (h - 1.4) / 2 - 0.25),
                         (-w / 2 + 0.3, -d / 2 - 0.3, oz + (h - 1.4) / 2 - 0.25),
                         (w / 2 - 0.3, -d / 2 - 0.3, oz + (h - 1.4) / 2 - 0.25),
                         (w / 2 - 0.3, -d / 2 - 0.05, oz + (h - 1.4) / 2 - 0.25)], 0.05, seg=8)


def hood(p, w=3.4, z0=6.6, ceil=9.9):
    p.box("Stainless", (w, 2.0, 0.9), (0, 0.15, z0 + 0.45), taper=0.45, taper_y=0.8, bevel=0.02, seg=1)
    p.box("Stainless", (1.3, 1.0, ceil - z0 - 0.9), (0, 0.6, z0 + 0.9 + (ceil - z0 - 0.9) / 2))
    p.box("Black_Plastic", (w - 0.3, 1.6, 0.04), (0, 0.15, z0))


def fridge(p, w=3.4, h=6.9, d=2.6):
    p.softbox("Stainless", (w, d, h), (0, 0, h / 2), round_=0.06, n=6)
    p.box("Black_Plastic", (0.03, 0.05, h * 0.62), (0, -d / 2 - 0.01, h * 0.69))
    p.box("Black_Plastic", (w - 0.1, 0.05, 0.04), (0, -d / 2 - 0.01, h * 0.37))
    for s in (-1, 1):
        x = s * 0.18
        p.tube("Stainless", [(x, -d / 2, h * 0.45), (x, -d / 2 - 0.3, h * 0.47), (x, -d / 2 - 0.3, h * 0.9),
                             (x, -d / 2, h * 0.92)], 0.06, seg=10)
    p.tube("Stainless", [(-w / 2 + 0.4, -d / 2, h * 0.33), (-w / 2 + 0.45, -d / 2 - 0.3, h * 0.33),
                         (w / 2 - 0.45, -d / 2 - 0.3, h * 0.33), (w / 2 - 0.4, -d / 2, h * 0.33)], 0.06, seg=10)
    p.box("Black_Plastic", (0.8, 0.08, 1.2), (-w / 4, -d / 2 - 0.02, h * 0.62))


def upper_cabinets(p, L, h=3.2, d=1.3, mat="Cabinet", glass=False):
    """Back on +Y at y=0, bottom at z=0."""
    p.box(mat, (L, d, h), (0, -d / 2, h / 2))
    p.box(mat, (L + 0.1, d + 0.2, 0.25), (0, -d / 2 - 0.05, h + 0.12), bevel=0.05, seg=2)
    n = max(1, round(L / 1.8))
    cw = L / n
    for i in range(n):
        x = -L / 2 + cw * (i + 0.5)
        shaker(p, mat, x, h / 2, cw - 0.06, h - 0.1, -d, hx=x + (cw * 0.35 if i % 2 else -cw * 0.35), hz=0.6)


def island(p, L=7.0, d=3.4, h=3.6):
    p.box("Black_Plastic", (L - 0.4, d - 0.6, 0.45), (0, 0.15, 0.225))
    p.box("Cabinet", (L, d - 0.4, h - 0.6), (0, 0.2, 0.45 + (h - 0.75) / 2))
    n = round(L / 2.2)
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        shaker(p, "Cabinet", x, h - 0.95, L / n - 0.08, 0.7, (d - 0.4) / 2 + 0.2 + 0.0, pull="bar", vertical=False)
    p.box("Marble", (L + 0.4, d + 1.0, 0.25), (0, -0.3, h + 0.12), bevel=0.04, seg=2)
    p.box("Wood_Light", (1.9, 1.2, 0.12), (1.6, 0.4, h + 0.31), bevel=0.04, seg=2)
    fruit_bowl(p, (-1.4, 0.2, h + 0.25), 0.9)
    vase_flowers(p, (0.3, 0.4, h + 0.25), 0.8)


def backsplash(p, L, h=2.4, mat="Tile_Subway"):
    p.box(mat, (L, 0.08, h), (0, -0.04, h / 2))


def coffee_maker(p):
    p.box("Black_Plastic", (0.9, 1.0, 1.4), (0, 0, 0.7), bevel=0.06, seg=2)
    p.box("Black_Plastic", (0.9, 0.5, 0.25), (0, -0.3, 1.32), bevel=0.04, seg=2)
    p.lathe("Glass", [(0.25, 0.05), (0.32, 0.25), (0.25, 0.55), (0.25, 0.6)], (0, -0.35, 0.0), seg=14, cap1=False)
    p.box("Chrome", (0.7, 0.6, 0.05), (0, -0.25, 0.03))


def knife_block(p):
    p.box("Wood_Light", (0.5, 0.8, 0.9), (0, 0, 0.45), rot=(0.35, 0, 0), bevel=0.04, seg=2)
    for i in range(4):
        p.box("Black_Plastic", (0.08, 0.1, 0.4), (-0.15 + i * 0.1, 0.1, 1.0), rot=(0.35, 0, 0))


# ---------------------------------------------------------------------------------------------
# office
# ---------------------------------------------------------------------------------------------
def desk(p, L=6.0, d=2.8, h=2.85, mat="Wood_Walnut"):
    p.box(mat, (L, d, 0.18), (0, 0, h - 0.09), bevel=0.04, seg=2)
    p.box(mat, (1.9, d - 0.2, h - 0.2), (L / 2 - 1.05, 0, (h - 0.2) / 2))
    for k in range(3):
        shaker(p, mat, L / 2 - 1.05, 0.3 + (h - 0.4) * (k + 0.5) / 3, 1.8, (h - 0.4) / 3 - 0.08, -(d - 0.2) / 2,
               pull="bar", vertical=False)
    for sy in (-1, 1):
        p.box(mat, (0.2, 0.2, h - 0.2), (-L / 2 + 0.2, sy * (d / 2 - 0.2), (h - 0.2) / 2))
    p.box(mat, (L - 2.2, 0.1, 1.2), (-0.9, d / 2 - 0.15, h - 0.8))
    # monitor, keyboard, mouse, mug, notebook
    p.box("Metal_Black", (0.9, 0.7, 0.05), (-0.5, d / 2 - 0.65, h + 0.025))
    p.box("Metal_Black", (0.18, 0.12, 0.95), (-0.5, d / 2 - 0.55, h + 0.5), rot=(-0.15, 0, 0))
    p.box("Black_Plastic", (3.2, 0.12, 1.85), (-0.5, d / 2 - 0.75, h + 1.45), bevel=0.03, seg=2)
    p.box("Screen", (3.08, 0.02, 1.73), (-0.5, d / 2 - 0.82, h + 1.45))
    p.box("Black_Plastic", (1.9, 0.65, 0.07), (-0.5, -0.35, h + 0.04), bevel=0.02, seg=2)
    for i in range(5):
        p.box("Black_Plastic", (1.75, 0.08, 0.04), (-0.5, -0.6 + i * 0.12, h + 0.09))
    p.softbox("Black_Plastic", (0.3, 0.5, 0.12), (0.85, -0.35, h + 0.06), round_=0.7)
    p.lathe("Pot_Ceramic", [(0.18, 0), (0.2, 0.42), (0.16, 0.42), (0.15, 0.05)], (1.4, 0.3, h), seg=16)
    p.box("Paper", (0.9, 1.2, 0.08), (-2.0, -0.2, h + 0.04), rot=(0, 0, 0.2))


def monitor_free():
    return None


# ---------------------------------------------------------------------------------------------
# bedroom
# ---------------------------------------------------------------------------------------------
def bed(layer, x, y, z, k, w, l, duvet="Duvet_Blue", pillows=("Linen_White", "Fabric_Navy"), headboard="Fabric_Linen",
        throw="Knit", room=None):
    """Upholstered bed: headboard at +Y. Creates the frame piece and a draped duvet piece."""
    p = Piece("Bed", layer, (x, y, z), k * math.pi / 2, room=room)
    fz = 1.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(p, "Wood_Walnut", sx * (w / 2), sy * (l / 2 - 0.1), 0.5, 0.15, 0.12)
    p.box(headboard, (w + 0.4, l + 0.2, 0.7), (0, 0.0, 0.5 + 0.35), bevel=0.15, seg=3)
    # channel-tufted headboard
    hb_h = 5.2
    n = max(4, int(w / 0.9))
    for i in range(n):
        cx = -(w + 0.4) / 2 + (w + 0.4) * (i + 0.5) / n
        p.softbox(headboard, ((w + 0.4) / n + 0.02, 0.5, hb_h - 0.3), (cx, l / 2 + 0.35, 0.5 + (hb_h - 0.3) / 2 + 0.05),
                  round_=0.35, puff=0.0, n=5)
    p.box(headboard, (w + 0.5, 0.3, hb_h), (0, l / 2 + 0.6, 0.5 + hb_h / 2), bevel=0.1, seg=3)
    # mattress + fitted sheet
    mz = fz + 0.2
    p.softbox("Linen_White", (w, l, 1.1), (0, 0, mz + 0.55), round_=0.18, n=6)
    top = mz + 1.1
    # pillows: two sleeping pillows per side, shams in front
    pw = min(2.3, (w - 0.3) / 2)
    cols = [-w / 4, w / 4] if w > 5 else [0.0]
    for cx in cols:
        pillow(p, pillows[0], pw * (1.0 if w > 5 else 1.4), 1.25, (cx, l / 2 - 0.9, top + 0.3), rot=(math.pi / 2 - 0.25, 0, 0),
               t=0.65)
        pillow(p, pillows[0], pw * (0.95 if w > 5 else 1.3), 1.2, (cx, l / 2 - 1.0, top + 0.95), rot=(1.1, 0, 0), t=0.6)
    if len(pillows) > 1:
        for cx in (cols if len(cols) > 1 else [0.0]):
            pillow(p, pillows[1], 1.6, 1.4, (cx * 0.6, l / 2 - 1.75, top + 0.9), rot=(0.9, 0, cx * 0.05), t=0.5)
    # duvet + turned-down cuff + throw
    d = Piece("Bed_Duvet", layer, (x, y, z), k * math.pi / 2, room=room)
    hang = 0.85
    y_head = l / 2 - 2.3
    seed = abs(hash((x, y))) % 97

    def fn(u, v):
        s = -w / 2 - hang + u * (w + 2 * hang)
        t = -l / 2 - hang + v * (y_head + l / 2 + hang)
        ox = max(0.0, abs(s) - w / 2)
        oy = max(0.0, -l / 2 - t)
        px = math.copysign(w / 2 + 0.2 * (1 - math.exp(-ox * 4)), s) if ox > 0 else s
        py = -l / 2 - 0.2 * (1 - math.exp(-oy * 4)) if oy > 0 else t
        drop = max(ox, oy)
        zz = top + 0.15 - drop - 0.15 * (1 - math.exp(-drop * 8))
        zz += 0.06 * mnoise.noise(Vector((s * 0.7, t * 0.7, seed)))
        zz += 0.12 * math.cos(s / (w / 2 + 0.01) * 1.2) * (1 if drop == 0 else 0)
        if ox > 0:
            px += math.copysign(0.12 * math.sin(t * 2.4 + seed) * min(ox, 1.0), s)
        if oy > 0:
            py -= 0.12 * math.sin(s * 2.6 + seed) * min(oy, 1.0)
        return (px, py, zz)
    d.sheet(duvet, fn, 44, 34)
    d.solidify = 0.22
    p.softbox(duvet, (w + 0.35, 1.3, 0.45), (0, y_head + 0.1, top + 0.2), round_=0.6, puff=0.3, n=6)
    p.softbox("Linen_White", (w + 0.3, 0.6, 0.2), (0, y_head + 0.7, top + 0.15), round_=0.6, n=5)
    if throw:
        t = Piece("Bed_Throw", layer, (x, y, z), k * math.pi / 2, room=room)

        def fn2(u, v):
            s = -w / 2 - 0.75 + u * (w + 1.5)
            ox = max(0.0, abs(s) - w / 2)
            px = math.copysign(w / 2 + 0.3 * (1 - math.exp(-ox * 4)), s) if ox > 0 else s
            py = -l / 2 + 0.6 + v * 1.8 + (0.1 * math.sin(s * 3) if ox > 0 else 0)
            zz = top + 0.42 - ox - 0.1 * (1 - math.exp(-ox * 8)) + 0.04 * math.sin(s * 5 + v * 3)
            return (px, py, zz)
        t.sheet(throw, fn2, 30, 6)
        t.solidify = 0.12
    return p


def curtains(layer, face, u, sill, w, h, mat, room, floor_z, ceil_z):
    """Rod + two pleated panels pulled to the sides of a window on an exterior wall."""
    axis, plane, sign = face
    rod_z = min(sill + h + 1.3, ceil_z - 0.7)
    rod_out = -(EXT + 0.45)
    rod = Piece("CurtainRod", layer, (0, 0, 0), 0.0, kind="Decor", room=room)
    half = w / 2 + 1.9
    rod.tube("Brass", [fpt(face, u - half, rod_z, rod_out), fpt(face, u + half, rod_z, rod_out)], 0.07, seg=10)
    for s in (-1, 1):
        rod.sphere("Brass", 0.16, fpt(face, u + s * (half + 0.12), rod_z, rod_out), seg=12, rings=8)
        rod.tube("Brass", [fpt(face, u + s * (half - 0.4), rod_z, -EXT), fpt(face, u + s * (half - 0.4), rod_z, rod_out)],
                 0.04, seg=6)
    panel_h = rod_z - 0.1 - floor_z - 0.05
    for s in (-1, 1):
        cp = Piece("Curtain", layer, (0, 0, 0), 0.0, kind="Decor", room=room)
        u_in = u + s * (w / 2 - 0.2)
        u_out = u + s * (half - 0.1)
        folds = 7

        def fn(a, b, u_in=u_in, u_out=u_out, s=s):
            uu = u_out + (u_in - u_out) * a
            amp = 0.2 + 0.08 * b
            out = rod_out + 0.1 + amp * math.sin(a * folds * 2 * math.pi) - 0.1 * b
            z = rod_z - 0.1 - b * panel_h
            return fpt(face, uu + s * 0.1 * b * a, z, out)
        cp.sheet(mat, fn, folds * 6, 22)
        cp.solidify = 0.05
        for i in range(8):
            a = i / 7
            uu = u_out + (u_in - u_out) * a
            cp.lathe("Brass", [(0.14, -0.04), (0.14, 0.04)], fpt(face, uu, rod_z, rod_out), seg=8,
                     rot=(0, math.pi / 2, 0) if axis == "y" else (math.pi / 2, 0, 0), cap0=False, cap1=False)
    _ = sign
    return rod


# ---------------------------------------------------------------------------------------------
# bathroom
# ---------------------------------------------------------------------------------------------
def freestanding_tub(p):
    p.lathe("Porcelain", [(0.9, 0.0), (1.55, 0.3), (1.75, 1.6), (1.82, 2.25), (1.72, 2.3), (1.6, 2.15), (1.4, 0.9),
                          (0.9, 0.55), (0.0, 0.5)], (0, 0, 0.1), seg=40, scale=(1.75, 1.0), cap1=False)
    p.lathe("Water", [(1.45, 1.7), (0.0, 1.7)], (0, 0, 0.1), seg=40, scale=(1.75, 1.0), cap0=False, cap1=False)
    # floor-mount filler
    x = 3.6
    p.tube("Chrome", [(x, 0, 0), (x, 0, 3.2), (x - 0.3, 0, 3.6), (x - 0.9, 0, 3.5), (x - 1.0, 0, 3.2)], 0.09, seg=12)
    p.cyl("Chrome", 0.25, 0.08, (x, 0, 0), seg=16)


def alcove_tub(p, L=7.0, d=3.0, back_h=6.0):
    """Tub against the back (+Y) wall spanning the alcove, tiled surround, shower, curtain."""
    p.basin("Porcelain", (L, d, 1.9), (0, 0, 0.95), rim=0.35, depth=1.45, bevel=0.1, taper=0.92)
    p.box("Water", (L - 1.2, d - 1.0, 0.04), (0, 0, 1.15))
    p.box("Tile_Shower", (L, 0.1, back_h), (0, d / 2 + 0.05, 1.9 + back_h / 2))
    for s in (-1, 1):
        p.box("Tile_Shower", (0.1, d, 6.0), (s * (L / 2 + 0.05), 0, 1.9 + 3.0))
    p.cyl("Chrome", 0.3, 0.1, (L / 2 - 1.0, d / 2 - 0.05, 4.5), rot=(math.pi / 2, 0, 0), seg=16)  # valve
    p.box("Chrome", (0.08, 0.5, 0.1), (L / 2 - 1.0, d / 2 - 0.3, 4.5), rot=(0, 0.4, 0))
    p.tube("Chrome", [(L / 2 - 1.0, d / 2, 7.0), (L / 2 - 1.0, d / 2 - 0.8, 7.2)], 0.06, seg=8)
    p.lathe("Chrome", [(0.05, 0), (0.35, -0.15), (0.4, -0.25), (0.0, -0.25)], (L / 2 - 1.0, d / 2 - 0.9, 7.25),
            rot=(0.4, 0, 0), seg=20)
    p.tube("Chrome", [(L / 2 - 1.0, d / 2 - 0.05, 2.3), (L / 2 - 1.0, d / 2 - 0.6, 2.3), (L / 2 - 1.0, d / 2 - 0.7, 2.1)],
           0.07, seg=8)
    # curtain rod + curtain, partly drawn
    rz = 8.0
    p.tube("Chrome", [(-L / 2, -d / 2 + 0.2, rz), (L / 2, -d / 2 + 0.2, rz)], 0.06, seg=8)
    c = Piece("ShowerCurtain", p.layer, p.loc, p.rot, kind="Decor", room=p.room)

    def fn(a, b):
        x = -L / 2 + 0.1 + a * (L * 0.55)
        y = -d / 2 + 0.25 + 0.22 * math.sin(a * 9 * 2 * math.pi) * (0.8 + 0.2 * b)
        return (x, y, rz - 0.1 - b * (rz - 2.4))
    c.sheet("Shower_Curtain", fn, 54, 16)
    c.solidify = 0.04


def toilet(p):
    """Tank against +Y."""
    p.lathe("Porcelain", [(0.55, 0.0), (0.6, 0.05), (0.45, 0.8), (0.75, 1.35), (0.82, 1.5), (0.7, 1.52), (0.55, 1.3),
                          (0.25, 0.9), (0.0, 0.88)], (0, -0.35, 0), seg=28, scale=(0.8, 1.15), cap1=False)
    p.lathe("Porcelain", [(0.8, 1.55), (0.84, 1.6), (0.82, 1.65), (0.62, 1.66), (0.58, 1.6)], (0, -0.35, 0), seg=28,
            scale=(0.82, 1.15), cap0=False, cap1=False)
    p.softbox("Porcelain", (1.9, 0.75, 1.5), (0, 0.75, 2.2), round_=0.12, n=5)
    p.softbox("Porcelain", (2.0, 0.85, 0.18), (0, 0.75, 3.0), round_=0.2, n=5)
    p.softbox("Porcelain", (1.4, 0.2, 1.6), (0, 0.42, 2.4), rot=(-0.1, 0, 0), round_=0.4, n=5)  # open lid
    p.box("Chrome", (0.35, 0.08, 0.08), (-0.75, 0.35, 2.7))


def vanity(p, L=6.0, d=2.1, h=3.2, sinks=2, mat="Cabinet_White"):
    p.box("Black_Plastic", (L - 0.2, d - 0.4, 0.4), (0, 0.15, 0.2))
    p.box(mat, (L, d - 0.1, h - 0.55), (0, 0.05, 0.4 + (h - 0.55) / 2))
    n = max(2, round(L / 1.8))
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        shaker(p, mat, x, 0.45 + (h - 0.65) / 2, L / n - 0.08, h - 0.75, -d / 2, hx=x + (0.35 if i % 2 else -0.35),
               hz=h - 0.6, handle="Chrome", pull="knob")
    tz = h + 0.1
    xs = [-L / 4, L / 4] if sinks == 2 else [0.0]
    edges = sorted([-L / 2 - 0.05] + [v for x in xs for v in (x - 0.8, x + 0.8)] + [L / 2 + 0.05])
    for a, b in zip(edges[0::2], edges[1::2]):
        p.box("Marble", (b - a, d + 0.1, 0.2), ((a + b) / 2, 0, tz), bevel=0.03, seg=2)
    for x in xs:
        p.box("Marble", (1.6, 0.35, 0.2), (x, d / 2 - 0.13, tz))
        p.box("Marble", (1.6, 0.25, 0.2), (x, -d / 2 + 0.07, tz))
        p.lathe("Porcelain", [(0.75, 0.1), (0.7, -0.05), (0.5, -0.45), (0.0, -0.5)], (x, -0.1, tz), seg=28,
                scale=(1.0, 0.75), cap0=False)
        fy = d / 2 - 0.3
        p.cyl("Chrome", 0.1, 0.25, (x, fy, tz + 0.1), seg=12)
        p.tube("Chrome", [(x, fy, tz + 0.3), (x, fy, tz + 0.95), (x, fy - 0.2, tz + 1.15), (x, fy - 0.6, tz + 1.05)],
               0.06, seg=10)
        for s in (-1, 1):
            p.cyl("Chrome", 0.07, 0.3, (x + s * 0.55, fy, tz + 0.1), seg=10)
    p.box("Marble", (L + 0.1, 0.12, 0.6), (0, d / 2 + 0.0, tz + 0.4))
    p.box("Towel_White", (1.0, 0.7, 0.45), (-L / 2 + 0.7, d / 2 - 0.5, tz + 0.32), bevel=0.15, seg=3)
    p.lathe("Glass", [(0.2, 0), (0.22, 0.5), (0.12, 0.55), (0.06, 0.62)], (L / 2 - 0.5, d / 2 - 0.4, tz + 0.1), seg=14)


def towel_bar(p, L=2.6, mat="Towel_White"):
    """Back on y=0."""
    for s in (-1, 1):
        p.cyl("Chrome", 0.1, 0.35, (s * L / 2, 0, 0), rot=(math.pi / 2, 0, 0), seg=10)
    p.tube("Chrome", [(-L / 2, -0.35, 0), (L / 2, -0.35, 0)], 0.04, seg=8)
    for side, ln in ((-1, 2.2), (1, 1.6)):
        p.softbox(mat, (L * 0.8, 0.15, ln), (0, -0.35 + side * 0.1, -ln / 2), round_=0.3, n=5)
    p.cyl(mat, 0.12, L * 0.8, (-L * 0.4, -0.35, 0.0), rot=(0, math.pi / 2, 0), seg=10)


def tp_holder(p):
    p.cyl("Chrome", 0.1, 0.25, (0, 0, 0), rot=(math.pi / 2, 0, 0), seg=10)
    p.tube("Chrome", [(0, -0.25, 0), (0.5, -0.25, 0)], 0.03, seg=6)
    p.cyl("Paper", 0.22, 0.4, (0.05, -0.25, 0), rot=(0, math.pi / 2, 0), seg=16)


# ---------------------------------------------------------------------------------------------
# kids
# ---------------------------------------------------------------------------------------------
def teddy(p, c, s=1.0):
    x, y, z = c
    p.softbox("Plush", (0.9 * s, 0.75 * s, 1.0 * s), (x, y, z + 0.5 * s), round_=0.9)
    p.softbox("Plush", (0.7 * s, 0.65 * s, 0.65 * s), (x, y - 0.05 * s, z + 1.3 * s), round_=0.95)
    for sx in (-1, 1):
        p.sphere("Plush", 0.15 * s, (x + sx * 0.25 * s, y, z + 1.6 * s), seg=10, rings=6)
        p.softbox("Plush", (0.3 * s, 0.6 * s, 0.3 * s), (x + sx * 0.3 * s, y - 0.35 * s, z + 0.15 * s), round_=0.9)
        p.softbox("Plush", (0.25 * s, 0.25 * s, 0.6 * s), (x + sx * 0.5 * s, y - 0.1 * s, z + 0.65 * s), round_=0.9,
                  rot=(0, sx * 0.4, 0))
        p.sphere("Black_Plastic", 0.05 * s, (x + sx * 0.12 * s, y - 0.36 * s, z + 1.4 * s), seg=8, rings=5)
    p.sphere("Fabric_Cream", 0.14 * s, (x, y - 0.38 * s, z + 1.25 * s), seg=10, rings=6)


def toy_box(p):
    p.box("Toy_Blue", (3.0, 1.8, 1.8), (0, 0, 0.9), bevel=0.08, seg=3)
    p.box("Wood_Light", (3.1, 1.9, 0.2), (0, 0.6, 1.95), rot=(-0.9, 0, 0), bevel=0.05, seg=2)
    r = rng(23)
    for i in range(5):
        p.box(r.choice(["Toy_Red", "Toy_Yellow", "Toy_Blue"]), (0.5, 0.5, 0.5),
              (-1.0 + i * 0.5, -0.3 + r.uniform(-0.2, 0.2), 1.85), rot=(0, 0, r.uniform(0, 1)), bevel=0.05, seg=2)
    p.sphere("Toy_Red", 0.45, (1.0, -0.2, 2.1), seg=16, rings=10)


def beanbag(p, mat="Fabric_Mustard"):
    p.lump(mat, 1.6, (0, 0, 1.0), seed=8, rough=0.1, scale=(1.0, 1.0, 0.65), subd=3)
    p.lump(mat, 1.1, (0, 0.6, 1.7), seed=9, rough=0.1, scale=(1.1, 0.7, 0.7), subd=3)


# ---------------------------------------------------------------------------------------------
# patio
# ---------------------------------------------------------------------------------------------
def patio_set(p):
    p.cyl("Metal_Black", 2.4, 0.12, (0, 0, 2.75), seg=40)
    p.cyl("Glass", 2.3, 0.05, (0, 0, 2.87), seg=40)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        p.tube("Metal_Black", [(0.5 * math.cos(a), 0.5 * math.sin(a), 2.7), (1.6 * math.cos(a), 1.6 * math.sin(a), 0.0)],
               0.07, seg=8)
    # umbrella
    p.cyl("Metal_Black", 0.08, 9.0, (0, 0, 0), seg=8)
    p.lathe("Fabric_Cream", [(4.6, 7.6), (3.0, 8.4), (0.15, 9.1), (0.0, 9.15)], seg=8, cap0=False)
    p.lathe("Fabric_Cream", [(4.6, 7.6), (4.62, 7.25)], seg=8, cap0=False, cap1=False)
    for i in range(8):
        a = 2 * math.pi * i / 8
        p.tube("Metal_Black", [(0, 0, 6.8), (2.2 * math.cos(a), 2.2 * math.sin(a), 8.25)], 0.03, seg=5)
    for i in range(4):
        a = i * math.pi / 2
        c = Vector((3.4 * math.cos(a), 3.4 * math.sin(a), 0))
        patio_chair(p, c, a + math.pi / 2)


def patio_chair(p, c, yaw):
    def T(x, y, z):
        cs, sn = math.cos(yaw), math.sin(yaw)
        return (c.x + cs * x - sn * y, c.y + sn * x + cs * y, z)
    for sx in (-1, 1):
        p.tube("Metal_Black", [T(sx * 0.9, -0.9, 0), T(sx * 0.9, -0.9, 1.7), T(sx * 0.95, 0.9, 1.7), T(sx * 0.9, 0.9, 0)],
               0.06, seg=8)
        p.tube("Metal_Black", [T(sx * 0.9, 0.9, 1.7), T(sx * 0.9, 1.2, 4.0)], 0.06, seg=8)
        p.tube("Metal_Black", [T(sx * 0.95, -0.7, 2.6), T(sx * 0.95, 1.0, 2.6)], 0.05, seg=8)
    p.softbox("Fabric_Navy", (1.9, 1.9, 0.35), T(0, 0, 1.9), rot=(0, 0, yaw), round_=0.5)
    p.softbox("Fabric_Navy", (1.8, 0.3, 2.0), T(0, 1.05, 3.0), rot=(-0.15, 0, yaw), round_=0.5, puff=0.3)


def grill(p):
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box("Metal_Black", (0.15, 0.15, 2.5), (sx * 1.3, sy * 0.8, 1.25))
    p.box("Metal_Black", (2.8, 1.7, 0.1), (0, 0, 0.5))
    p.box("Stainless", (3.0, 1.9, 1.0), (0, 0, 2.9), bevel=0.06, seg=2)
    p.softbox("Stainless", (3.0, 1.9, 1.2), (0, 0.05, 3.5), round_=0.35, n=6)
    p.tube("Stainless", [(-1.0, -1.0, 3.6), (-1.0, -1.3, 3.6), (1.0, -1.3, 3.6), (1.0, -1.0, 3.6)], 0.05, seg=8)
    for s in (-1, 1):
        p.box("Stainless", (1.3, 1.6, 0.1), (s * 2.2, 0, 3.3), bevel=0.03, seg=2)
    for i in range(4):
        p.cyl("Black_Plastic", 0.12, 0.15, (-0.9 + i * 0.6, -0.95, 2.7), rot=(math.pi / 2, 0, 0), seg=12)
    for sx in (-1, 1):
        p.cyl("Rubber", 0.3, 0.15, (sx * 1.3, -0.85, 0.3), rot=(math.pi / 2, 0, 0), seg=16)


def planter(p, kind="bushy", s=1.2, seed=31):
    plant(p, kind, s, seed, pot="Pot_Terracotta")


_ = (fixtures,)
