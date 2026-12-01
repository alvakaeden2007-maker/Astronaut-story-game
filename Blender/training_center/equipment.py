"""
What fills each room (metres, world coordinates). One function per `equip` key in plan.SPACES;
each gets the room's Space and draws into its own Piece. House furniture (stud-scale) is reused
through F(), which places it at 0.28 scale.
"""

import math
import random

from house import furniture as fu
from house.core import Piece, place

from . import plan

STUD = 0.28
EQUIP = {}


def equip(fn):
    EQUIP[fn.__name__] = fn
    return fn


def F(func, name, room, x, y, k=0.0, *args, z=0.0, **kw):
    """House furniture at real scale: func(piece, *args)."""
    p = place(name, "Furniture", x, y, z, k, room=room.id)
    p.scale = STUD
    func(p, *args, **kw)
    return p


def R(room):
    return Piece(f"Equip_{room.id}", "Equipment", kind="Equipment", room=room.id)


def box(p, mat, x0, x1, y0, y1, z0, z1, **kw):
    p.box(mat, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), **kw)


def railing(p, pts, h=1.07, mat="Steel_Rail"):
    """Safety railing along a polyline: posts every ~1.5 m, top and mid rails."""
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max(1, int(math.hypot(dx, dy) / 1.5))
        for k in range(n + 1):
            x, y = a[0] + dx * k / n, a[1] + dy * k / n
            p.cyl(mat, 0.025, h, (x, y, 0.0), seg=8)
    for z in (h, h * 0.5):
        p.tube(mat, [(x, y, z) for x, y in pts], 0.025, seg=8)


def truss(p, a, b, w=0.6, mat="Crane_Yellow"):
    """Box truss between two points (4 chords, cross bracing)."""
    import mathutils
    A, B = mathutils.Vector(a), mathutils.Vector(b)
    d = (B - A)
    ln = d.length
    t = d.normalized()
    up = mathutils.Vector((0, 0, 1)) if abs(t.z) < 0.9 else mathutils.Vector((1, 0, 0))
    u = t.cross(up).normalized() * w / 2
    v = t.cross(u).normalized() * w / 2
    corners = [u + v, u - v, -u - v, -u + v]
    for c in corners:
        p.tube(mat, [A + c, B + c], 0.04, seg=6)
    n = max(1, int(ln / w))
    for k in range(n):
        p0, p1 = A + d * (k / n), A + d * ((k + 1) / n)
        for i in range(4):
            p.tube(mat, [p0 + corners[i], p1 + corners[(i + 1) % 4]], 0.02, seg=4)


def crane(p, x0, x1, y0, y1, z, bridge_x=None):
    """Overhead bridge crane: runway beams along X at y0/y1, bridge across, hoist + hook."""
    for y in (y0, y1):
        box(p, "Crane_Yellow", x0, x1, y - 0.25, y + 0.25, z - 0.8, z)
    bx = bridge_x if bridge_x is not None else (x0 + x1) / 2
    box(p, "Crane_Yellow", bx - 0.6, bx + 0.6, y0, y1, z - 1.6, z - 0.6)
    hy = (y0 + y1) / 2
    box(p, "Steel_Dark", bx - 1.0, bx + 1.0, hy - 1.2, hy + 1.2, z - 2.6, z - 1.6)
    p.cyl("Steel_Rail", 0.03, 4.0, (bx, hy, z - 6.6), seg=6)
    p.lathe("Crane_Yellow", [(0.0, z - 7.2), (0.25, z - 7.0), (0.25, z - 6.6), (0.0, z - 6.5)], c=(bx, hy, 0), seg=12)
    p.tube("Steel_Dark", [(bx, hy, z - 7.2), (bx, hy - 0.25, z - 7.5), (bx, hy - 0.05, z - 7.7), (bx, hy + 0.15, z - 7.55)],
           0.05, seg=6)


def module(p, c, length, r=2.1, axis="x", mat="Module_White", hatches=True):
    """Pressurised module mockup: cylinder with end cones, ring frames, a hatch at each end."""
    x, y, z = c
    rot = (0, math.pi / 2, 0) if axis == "x" else (math.pi / 2, 0, 0)
    p.cyl(mat, r, length, (x - length / 2, y, z) if axis == "x" else (x, y + length / 2, z), rot=rot if axis == "x"
          else (math.pi / 2, 0, 0), seg=32)
    for k in range(int(length // 1.5) + 1):
        o = -length / 2 + k * length / max(1, int(length // 1.5))
        pos = (x + o, y, z) if axis == "x" else (x, y + o, z)
        p.cyl("Steel_Frame", r + 0.04, 0.08, (pos[0] - 0.04, pos[1], pos[2]) if axis == "x" else
              (pos[0], pos[1] + 0.04, pos[2]), rot=rot if axis == "x" else (math.pi / 2, 0, 0), seg=32)
    if hatches:
        for s in (-1, 1):
            pos = (x + s * (length / 2 + 0.1), y, z) if axis == "x" else (x, y + s * (length / 2 + 0.1), z)
            p.cyl("Steel_Frame", 0.6, 0.2, (pos[0] - 0.1, pos[1], pos[2]) if axis == "x" else (pos[0], pos[1] + 0.1, pos[2]),
                  rot=rot if axis == "x" else (math.pi / 2, 0, 0), seg=24)


def monitor(p, x, y, z, yaw, w=0.6, h=0.36):
    c, s = math.cos(yaw), math.sin(yaw)
    p.box("Black_Plastic", (w, 0.04, h), (x, y, z + h / 2 + 0.12), rot=(0, 0, yaw))
    p.box("Screen_On", (w - 0.03, 0.01, h - 0.03), (x + s * 0.025, y - c * 0.025, z + h / 2 + 0.12), rot=(0, 0, yaw))
    p.box("Black_Plastic", (0.05, 0.05, 0.12), (x, y, z + 0.06), rot=(0, 0, yaw))


def desk_row(p, x0, x1, y, z, depth=0.8, facing=-1, monitors=2, chair=True):
    """A run of work desks along X, users facing `facing` (+1 = north)."""
    box(p, "Desk_Top", x0, x1, y - depth / 2, y + depth / 2, z + 0.72, z + 0.75)
    box(p, "Desk_Body", x0, x1, y - depth / 2 + 0.05, y + depth / 2 - 0.05, z, z + 0.72)
    n = max(1, int((x1 - x0) / 1.6))
    yaw = 0.0 if facing < 0 else math.pi
    for k in range(n):
        cx = x0 + (k + 0.5) * (x1 - x0) / n
        for m in range(monitors):
            monitor(p, cx + (m - (monitors - 1) / 2) * 0.62, y - facing * depth * 0.25, z + 0.75, yaw)
        if chair:
            cy = y + facing * (depth / 2 + 0.45)
            p.cyl("Black_Plastic", 0.3, 0.05, (cx, cy, z + 0.05), seg=12)
            p.cyl("Steel_Rail", 0.03, 0.4, (cx, cy, z + 0.05), seg=6)
            p.softbox("Fabric_Navy", (0.5, 0.5, 0.1), (cx, cy, z + 0.5), round_=0.4, n=4)
            p.softbox("Fabric_Navy", (0.48, 0.08, 0.55), (cx, cy + facing * 0.24, z + 0.85), round_=0.4, n=4)


def bench_table(p, x, y, w=1.8, d=0.8, h=0.75, top="Desk_Top"):
    box(p, top, x - w / 2, x + w / 2, y - d / 2, y + d / 2, h - 0.04, h)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.cyl("Steel_Rail", 0.025, h - 0.04, (x + sx * (w / 2 - 0.06), y + sy * (d / 2 - 0.06), 0.0), seg=6)


def stool_chair(p, x, y, yaw=0.0, mat="Fabric_Navy"):
    c, s = math.cos(yaw), math.sin(yaw)
    for dx, dy in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
        p.cyl("Steel_Rail", 0.015, 0.45, (x + dx, y + dy, 0.0), seg=5)
    p.box(mat, (0.46, 0.46, 0.05), (x, y, 0.47))
    p.box(mat, (0.46, 0.04, 0.4), (x - s * 0.22, y + c * 0.22, 0.72), rot=(0, 0, yaw))


def suit(p, x, y, yaw=0.0):
    """An EVA suit on a stand: torso, helmet with gold visor, backpack, limbs."""
    c, s = math.cos(yaw), math.sin(yaw)

    def at(dx, dy, z):
        return (x + c * dx - s * dy, y + s * dx + c * dy, z)
    p.cyl("Steel_Dark", 0.3, 0.05, at(0, 0, 0), seg=16)
    p.cyl("Steel_Rail", 0.04, 1.0, at(0, 0.0, 0.05), seg=8)
    for sx in (-1, 1):
        p.softbox("Suit_White", (0.2, 0.22, 0.85), at(sx * 0.13, 0, 0.55), round_=0.6, n=4)
        p.softbox("Suit_Grey", (0.22, 0.3, 0.12), at(sx * 0.13, -0.04, 0.1), round_=0.5, n=4)
        p.softbox("Suit_White", (0.17, 0.18, 0.7), at(sx * 0.36, 0, 1.15), rot=(0, sx * 0.25, yaw), round_=0.6, n=4)
        p.softbox("Suit_Grey", (0.12, 0.12, 0.14), at(sx * 0.44, 0, 0.78), round_=0.6, n=4)
    p.softbox("Suit_White", (0.6, 0.42, 0.65), at(0, 0, 1.3), round_=0.5, n=5)
    p.softbox("Suit_White", (0.5, 0.25, 0.6), at(0, 0.3, 1.32), round_=0.3, n=4)
    p.box("Suit_Grey", (0.3, 0.05, 0.18), at(0, -0.23, 1.25), rot=(0, 0, yaw))
    p.sphere("Visor", 0.19, at(0, -0.02, 1.8), seg=20, rings=12)
    p.sphere("Suit_White", 0.2, at(0, 0.03, 1.81), seg=20, rings=12, scale=(1, 1, 1))


def capsule(p, x, y, z, r=2.5, h=3.3, mat="Module_White"):
    """A generic crew capsule: truncated cone with heat shield and docking tunnel."""
    p.lathe(mat, [(r, 0.0), (r * 0.98, 0.15), (r * 0.42, h), (r * 0.42, h + 0.05)], c=(x, y, z), seg=40)
    p.lathe("Heat_Shield", [(r + 0.05, 0.02), (r * 0.6, -0.45), (0.0, -0.55)], c=(x, y, z), seg=40, cap0=False)
    p.cyl("Steel_Frame", r * 0.32, 0.6, (x, y, z + h), seg=24)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        p.box("Visor", (0.45, 0.05, 0.4), (x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7, z + h * 0.42),
              rot=(0.35, 0, a + math.pi / 2))


def rocks(p, cx, cy, spread, n, seed, mat="Rock"):
    r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(0, spread)
        s = r.uniform(0.15, 0.8)
        p.lump(mat, s, (cx + math.cos(a) * d, cy + math.sin(a) * d, s * 0.3), seed=seed * 7 + i, rough=0.35, freq=1.6,
               subd=2, scale=(1, r.uniform(0.7, 1.2), 0.7))


def pool(p, x0, x1, y0, y1, depth, tile="Tile_Pool", ladders=True):
    """Sunk pool: tiled basin walls and floor, coping, water surface, ladders."""
    box(p, tile, x0, x1, y0, y1, -depth - 0.3, -depth)
    for a0, a1, b0, b1 in ((x0 - 0.3, x0, y0, y1), (x1, x1 + 0.3, y0, y1), (x0 - 0.3, x1 + 0.3, y0 - 0.3, y0),
                           (x0 - 0.3, x1 + 0.3, y1, y1 + 0.3)):
        box(p, tile, a0, a1, b0, b1, -depth, 0.0)
    for a0, a1, b0, b1 in ((x0 - 0.5, x0, y0 - 0.5, y1 + 0.5), (x1, x1 + 0.5, y0 - 0.5, y1 + 0.5),
                           (x0, x1, y0 - 0.5, y0), (x0, x1, y1, y1 + 0.5)):
        box(p, "Concrete_Light", a0, a1, b0, b1, -0.05, 0.08, bevel=0.03, seg=2)
    box(p, "Pool_Water", x0, x1, y0, y1, -0.45, -0.4)
    for k in range(1, int((x1 - x0) / 2.5)):  # lane-line tiles on the floor
        x = x0 + k * 2.5
        box(p, "Tile_Dark", x - 0.12, x + 0.12, y0 + 1.5, y1 - 1.5, -depth - 0.0, -depth + 0.01)
    if ladders:
        for x in (x0 + 2.0, x1 - 2.0):
            for sx in (-0.3, 0.3):
                p.tube("Steel_Rail", [(x + sx, y0 + 0.05, -1.8), (x + sx, y0 + 0.05, 0.0), (x + sx, y0 - 0.35, 0.5),
                                      (x + sx, y0 - 0.45, 0.0)], 0.025, seg=8)
            for k in range(5):
                box(p, "Steel_Rail", x - 0.3, x + 0.3, y0, y0 + 0.08, -1.6 + k * 0.35, -1.57 + k * 0.35)


# ======================================================================================= rooms
@equip
def nbl(s):
    p = R(s)
    x0, x1, y0, y1 = s.holes[0]
    depth = 12.0
    pool(p, x0, x1, y0, y1, depth)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # station mockup on the pool floor: two modules + node + truss segment
    module(p, (cx, cy - 6, -depth + 3.2), 11.0, 2.1, "x")
    module(p, (cx, cy + 6, -depth + 3.2), 11.0, 2.1, "x")
    p.cyl("Module_White", 2.4, 4.6, (cx, cy - 2.3, -depth + 3.2), rot=(-math.pi / 2, 0, 0), seg=32)  # node
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.cyl("Steel_Dark", 0.12, 1.0, (cx + sx * 4, cy + sy * 6, -depth), seg=8)
    truss(p, (x0 + 3, y1 - 6, -depth + 1.5), (x1 - 3, y1 - 6, -depth + 1.5), 1.6, "Steel_Frame")
    for k in range(3):  # solar-array mockup panels on the truss
        box(p, "Solar_Panel", x0 + 6 + k * 8, x0 + 12 + k * 8, y1 - 8.5, y1 - 3.5, -depth + 3.0, -depth + 3.05)
    # diver platforms (lifts) at the pool edge
    for x in (x0 + 4, x1 - 4):
        box(p, "Grating", x - 1.5, x + 1.5, y0 - 3.0, y0 - 0.5, 0.0, 0.15)
        truss(p, (x, y0 - 0.2, -depth + 0.5), (x, y0 - 0.2, 6.0), 1.2, "Crane_Yellow")
    railing(p, [(x0 - 0.6, y0 - 0.6), (x0 - 0.6, y1 + 0.6), (x1 + 0.6, y1 + 0.6), (x1 + 0.6, y0 - 0.6)])
    crane(p, s.rect[0] + 1, s.rect[1] - 1, y0 - 2, y1 + 2, s.h - 1.0)
    # control room overlooking the pool (mezzanine with glass) + scuba racks + deck stair
    mx0, mx1, my0, my1 = s.rect[0] + 1, s.rect[0] + 9, s.rect[3] - 7, s.rect[3] - 1
    box(p, "Concrete_Light", mx0, mx1, my0, my1, 5.0, 5.3)
    for x in (mx0, mx1):
        for y in (my0, my1):
            box(p, "Steel_Frame", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, 5.0)
    box(p, "Glass", mx0, mx1, my0 - 0.02, my0 + 0.02, 5.3, 7.8)
    box(p, "Panel_White", mx0, mx1, my0, my1, 7.8, 8.0)
    desk_row(p, mx0 + 1, mx1 - 1, my0 + 1.2, 5.3, facing=1)
    for k in range(12):
        sx = x1 - 2 - k * 0.6
        p.cyl("Scuba_Yellow", 0.09, 0.65, (sx, y1 + 2.5, 0.05), seg=10)
    box(p, "Steel_Frame", x1 - 9.5, x1 - 1.5, y1 + 2.2, y1 + 2.8, 0.0, 0.05)


@equip
def suit_lab(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(5):
        suit(p, x0 + 3 + k * 2.4, y1 - 2.0, math.pi)
    for k in range(3):
        bench_table(p, x0 + 5 + k * 6, y0 + 5, 3.0, 1.0, 0.9)
        p.box("Glass", (1.2, 0.6, 0.6), (x0 + 5 + k * 6, y0 + 5, 1.2))  # glove boxes
    for k in range(6):
        box(p, "Steel_Dark", x1 - 1.2, x1 - 0.3, y0 + 2 + k * 2.4, y0 + 4 + k * 2.4, 0.0, 2.2)
    for k in range(2):
        p.cyl("Module_White", 0.9, 2.2, (x0 + 18 + k * 2.2, y0 + 12, 0.0), seg=24)  # drying/test stands


@equip
def vacuum(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 2
    p.cyl("Stainless", 4.5, 12.0, (cx, cy - 6, 5.0), rot=(-math.pi / 2, 0, 0), seg=48)
    p.lathe("Stainless", [(4.5, 0.0), (4.2, 0.9), (2.5, 1.7), (0.0, 1.9)], c=(cx, cy + 6, 5.0),
            rot=(-math.pi / 2, 0, 0), seg=48)
    p.cyl("Steel_Dark", 4.6, 0.5, (cx, cy - 6.5, 5.0), rot=(-math.pi / 2, 0, 0), seg=48)  # door ring
    for k in range(4):
        box(p, "Steel_Frame", cx - 4, cx + 4, cy - 5 + k * 3.4, cy - 4.6 + k * 3.4, 0.0, 0.8)
    for k in range(4):
        p.cyl("Steel_Dark", 0.6, 2.0, (x1 - 2, y0 + 3 + k * 2, 0.0), seg=16)  # vacuum pumps
    desk_row(p, x0 + 1.5, x0 + 8, y0 + 2, 0.0, facing=1)
    railing(p, [(cx - 5.5, cy - 7), (cx - 5.5, cy + 8), (cx + 5.5, cy + 8), (cx + 5.5, cy - 7)])


@equip
def tool_lab(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(4):
        bench_table(p, (x0 + x1) / 2, y0 + 4 + k * 5.5, 6.0, 1.2, 0.95)
        for j in range(5):
            p.box(["Steel_Dark", "Safety_Yellow", "Module_White"][j % 3], (0.3, 0.2, 0.25),
                  ((x0 + x1) / 2 - 2 + j, y0 + 4 + k * 5.5, 1.08), bevel=0.02, seg=1)
    for k in range(6):
        box(p, "Pegboard", x0 + 0.05, x0 + 0.1, y0 + 2 + k * 4, y0 + 5 + k * 4, 1.0, 2.4)


@equip
def water_survival(s):
    p = R(s)
    x0, x1, y0, y1 = s.holes[0]
    pool(p, x0, x1, y0, y1, 4.0)
    capsule(p, (x0 + x1) / 2, (y0 + y1) / 2, -0.9, 2.3, 3.0)
    p.lump("Raft_Orange", 1.5, (x0 + 4, y1 - 4, -0.25), seed=3, rough=0.08, scale=(1.4, 1.0, 0.25))
    truss(p, (x1 + 1.5, (y0 + y1) / 2, 0.0), (x1 + 1.5, (y0 + y1) / 2, 7.0), 0.8, "Crane_Yellow")  # davit
    truss(p, (x1 + 1.5, (y0 + y1) / 2, 7.0), (x1 - 6, (y0 + y1) / 2, 7.0), 0.6, "Crane_Yellow")
    p.cyl("Steel_Rail", 0.02, 6.0, (x1 - 6, (y0 + y1) / 2, 1.0), seg=6)
    for k in range(4):  # wave-maker paddles
        box(p, "Steel_Dark", x0 + 1 + k * 4.4, x0 + 4.4 + k * 4.4, y1 - 0.5, y1 - 0.1, -3.5, 0.3)
    railing(p, [(x0 - 0.6, y0 - 0.6), (x1 + 0.6, y0 - 0.6)])
    for k in range(10):
        p.cyl("Raft_Orange", 0.3, 0.05, (s.rect[0] + 2 + k * 1.0, s.rect[3] - 1.2, 1.5), rot=(math.pi / 2, 0, 0),
              seg=16)  # life rings on the wall


@equip
def altitude(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box(p, "Chamber_Grey", cx - 4, cx + 4, cy - 8, cy + 8, 0.0, 3.2, bevel=0.2, seg=3)
    for k in range(5):
        for sx in (-1, 1):
            p.cyl("Visor", 0.28, 0.1, (cx + sx * 4.02, cy - 6 + k * 3, 1.6), rot=(0, math.pi / 2, 0), seg=20)
    box(p, "Steel_Dark", cx - 0.8, cx + 0.8, cy - 8.05, cy - 8.0, 0.1, 2.1)
    desk_row(p, x0 + 1, x1 - 1, y0 + 2.0, 0.0, facing=1, monitors=3)


@equip
def lockers(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(6):
        y = y0 + 3 + k * 5
        box(p, "Locker_Blue", x0 + 1, x1 - 1, y - 0.25, y + 0.25, 0.0, 1.9)
        for j in range(int((x1 - x0 - 2) / 0.4)):
            box(p, "Steel_Dark", x0 + 1 + j * 0.4 + 0.02, x0 + 1 + j * 0.4 + 0.04, y - 0.26, y + 0.26, 0.1, 1.85)
        box(p, "Wood_Bench", x0 + 2, x1 - 2, y + 1.3, y + 1.7, 0.42, 0.47)


@equip
def centrifuge(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R_ = 15.0
    p.cyl("Concrete_Light", R_ + 3.0, 0.1, (cx, cy, 0.0), seg=64)
    p.tube("Safety_Yellow", [(cx + (R_ + 2.5) * math.cos(a), cy + (R_ + 2.5) * math.sin(a), 0.11)
                             for a in [2 * math.pi * k / 64 for k in range(65)]], 0.05, seg=4, cap=False)
    p.cyl("Steel_Dark", 3.0, 3.5, (cx, cy, 0.0), seg=40)  # drive housing
    p.cyl("Stainless", 2.0, 1.2, (cx, cy, 3.5), seg=40)
    ang = math.radians(25)
    tip = (cx + R_ * math.cos(ang), cy + R_ * math.sin(ang), 4.0)
    truss(p, (cx, cy, 4.2), tip, 1.6, "Centrifuge_Blue")
    mid = ((cx + tip[0]) / 2, (cy + tip[1]) / 2, 4.2)
    p.box("Centrifuge_Blue", (R_, 0.9, 0.7), mid, rot=(0, 0, ang), bevel=0.05, seg=2)
    back = (cx - 6 * math.cos(ang), cy - 6 * math.sin(ang), 4.2)
    truss(p, (cx, cy, 4.2), back, 1.6, "Centrifuge_Blue")
    p.box("Steel_Dark", (2.2, 2.2, 2.2), back, rot=(0, 0, ang))  # counterweight
    # gondola: gimballed capsule in a yoke
    p.tube("Centrifuge_Blue", [(tip[0], tip[1] - 1.8, tip[2] + 0.6), (tip[0], tip[1] - 1.8, tip[2] - 1.0),
                               (tip[0], tip[1] + 1.8, tip[2] - 1.0), (tip[0], tip[1] + 1.8, tip[2] + 0.6)], 0.12, seg=10)
    p.sphere("Module_White", 1.5, (tip[0], tip[1], tip[2] - 1.2), scale=(1.2, 1.0, 1.0), seg=32, rings=16)
    p.cyl("Visor", 0.5, 0.1, (tip[0] + 1.75, tip[1], tip[2] - 1.0), rot=(0, math.pi / 2, 0), seg=20)
    # boarding platform
    box(p, "Grating", cx + R_ + 3.5, cx + R_ + 7.0, cy - 2, cy + 2, 0.0, 2.2)
    railing(p, [(cx + R_ + 3.5, cy - 2), (cx + R_ + 7.0, cy - 2)], 1.07)
    for k in range(10):
        box(p, "Grating", cx + R_ + 7.0 + k * 0.28, cx + R_ + 7.3 + k * 0.28, cy - 1, cy + 1, 0.0, 2.2 - k * 0.22)


@equip
def test_control(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(4):
        y = y0 + 6 + k * 9
        box(p, "Desk_Top", x0 + 1.0, x0 + 2.0, y - 3, y + 3, 0.72, 0.75)
        box(p, "Desk_Body", x0 + 1.05, x0 + 1.95, y - 2.95, y + 2.95, 0.0, 0.72)
        for j in range(4):
            monitor(p, x0 + 1.35, y - 2.1 + j * 1.4, 0.75, math.pi / 2)
        for j in range(3):
            stool_chair(p, x0 + 2.6, y - 1.5 + j * 1.5, math.pi / 2)


@equip
def mat(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zc = 4.5
    for k, (r, rot) in enumerate(((3.6, (math.pi / 2, 0, 0)), (3.0, (0, math.pi / 2, 0)), (2.4, (0.0, 0.0, 0.0)))):
        pts = []
        for i in range(73):
            a = 2 * math.pi * i / 72
            v = [r * math.cos(a), r * math.sin(a), 0.0]
            if rot[0]:
                v = [v[0], 0.0, v[1]]
            elif rot[1]:
                v = [0.0, v[0], v[1]]
            pts.append((cx + v[0], cy + v[1], zc + v[2]))
        p.tube(["Centrifuge_Blue", "Safety_Yellow", "Stainless"][k], pts, 0.12, seg=10, cap=False)
    p.box("Fabric_Navy", (0.7, 0.8, 1.2), (cx, cy, zc), bevel=0.15, seg=3)  # seat
    p.box("Steel_Dark", (0.8, 0.5, 0.2), (cx, cy, zc - 0.7))
    for sx in (-1, 1):  # A-frame stand
        p.tube("Steel_Dark", [(cx + sx * 4.6, cy - 2.5, 0.0), (cx + sx * 3.8, cy, zc), (cx + sx * 4.6, cy + 2.5, 0.0)],
               0.18, seg=10)
        p.cyl("Steel_Dark", 0.5, 0.6, (cx + sx * 3.6, cy, zc - 0.3), rot=(0, math.pi / 2, 0), seg=20)
    box(p, "Rubber_Mat", cx - 6, cx + 6, cy - 5, cy + 5, 0.0, 0.03)
    railing(p, [(cx - 6.5, cy - 5.5), (cx + 6.5, cy - 5.5), (cx + 6.5, cy + 5.5)])


@equip
def vestibular(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(3):  # rotating chairs
        x, y = x0 + 4 + k * 6, y0 + 5
        p.cyl("Steel_Dark", 0.6, 0.1, (x, y, 0.0), seg=24)
        p.cyl("Stainless", 0.08, 0.5, (x, y, 0.1), seg=10)
        p.softbox("Fabric_Navy", (0.6, 0.6, 0.12), (x, y, 0.65), round_=0.4)
        p.softbox("Fabric_Navy", (0.6, 0.1, 0.8), (x, y + 0.3, 1.1), round_=0.4)
        p.sphere("Black_Plastic", 0.25, (x, y + 0.1, 1.6), scale=(1, 0.9, 1.1), seg=16, rings=10)  # visor goggle hood
    for k in range(2):  # tilt tables
        x, y = x0 + 6 + k * 8, y1 - 5
        box(p, "Vinyl_Pad", x - 0.4, x + 0.4, y - 1.0, y + 1.0, 0.9, 1.0)
        p.cyl("Steel_Dark", 0.08, 0.9, (x, y, 0.0), seg=8)
    box(p, "Chamber_Grey", x1 - 5, x1 - 1, y1 - 5, y1 - 1, 0.0, 2.4)  # posturography booth
    desk_row(p, x1 - 8, x1 - 2, y0 + 1.5, 0.0, facing=1)


@equip
def mockup(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    # station segment: three modules on stands, linked, with access platforms
    for k, (x, length) in enumerate(((x0 + 12, 12.0), (x0 + 26, 9.0))):
        module(p, (x, y0 + 12, 3.6), length, 2.2, "x")
        for sx in (-1, 1):
            box(p, "Steel_Dark", x + sx * length * 0.3 - 0.4, x + sx * length * 0.3 + 0.4, y0 + 10.5, y0 + 13.5, 0.0, 1.5)
        box(p, "Grating", x - length / 2, x + length / 2, y0 + 15, y0 + 17, 2.4, 2.55)
        railing(p, [(x - length / 2, y0 + 17), (x + length / 2, y0 + 17)])
    capsule(p, x1 - 14, y0 + 13, 1.2, 2.6, 3.4)
    box(p, "Steel_Dark", x1 - 17, x1 - 11, y0 + 10, y0 + 16, 0.0, 0.7)
    # rover mockup
    rx, ry = x1 - 12, y1 - 10
    box(p, "Module_White", rx - 2.2, rx + 2.2, ry - 1.4, ry + 1.4, 0.8, 1.5, bevel=0.1, seg=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.cyl("Black_Plastic", 0.55, 0.4, (rx + sx * 1.6, ry + sy * 1.5 - (0.4 if sy > 0 else 0), 0.55),
                  rot=(math.pi / 2, 0, 0), seg=24)
    box(p, "Visor", rx + 1.0, rx + 2.0, ry - 1.2, ry + 1.2, 1.5, 2.6)
    # mezzanine viewing gallery along the south wall
    box(p, "Concrete_Light", x0 + 1, x1 - 1, y0 + 0.5, y0 + 4, 6.0, 6.3)
    railing(p, [(x0 + 1, y0 + 4), (x1 - 1, y0 + 4)])
    for k in range(8):
        x = x0 + 3 + k * (x1 - x0 - 6) / 7
        box(p, "Steel_Frame", x - 0.15, x + 0.15, y0 + 3.6, y0 + 3.9, 0.0, 6.0)
    crane(p, x0 + 1, x1 - 1, y0 + 5, y1 - 2, s.h - 1.5, bridge_x=x0 + 30)


@equip
def flight_sim(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(4):
        cx, cy = x0 + 5 + (k % 2) * 13, y0 + 7 + (k // 2) * 11
        base = 1.6
        for i in range(6):  # hexapod motion platform
            a = 2 * math.pi * i / 6
            b = a + (0.5 if i % 2 else -0.5)
            p.tube("Stainless", [(cx + 2.2 * math.cos(a), cy + 2.2 * math.sin(a), 0.1),
                                 (cx + 1.4 * math.cos(b), cy + 1.4 * math.sin(b), base)], 0.1, seg=8)
            p.cyl("Steel_Dark", 0.25, 0.1, (cx + 2.2 * math.cos(a), cy + 2.2 * math.sin(a), 0.0), seg=12)
        box(p, "Steel_Dark", cx - 1.8, cx + 1.8, cy - 1.8, cy + 1.8, base, base + 0.2)
        p.softbox("Sim_Shell", (3.4, 3.8, 2.6), (cx, cy, base + 1.5), round_=0.35, n=6)
        p.box("Visor", (2.6, 0.1, 0.9), (cx, cy - 1.9, base + 1.9), rot=(0.4, 0, 0))
        box(p, "Grating", cx + 2.2, cx + 4.2, cy - 0.6, cy + 0.6, 0.0, 1.6)  # access gantry
    desk_row(p, x1 - 7, x1 - 1, y0 + 2, 0.0, facing=1, monitors=3)
    desk_row(p, x1 - 7, x1 - 1, y1 - 2, 0.0, facing=-1, monitors=3)


@equip
def robotics(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box(p, "Steel_Dark", x0 + 2, x1 - 2, cy - 0.6, cy + 0.6, 0.0, 0.5)  # rail track
    bx = cx - 4
    box(p, "Module_White", bx - 1.5, bx + 1.5, cy - 1.2, cy + 1.2, 0.5, 1.5, bevel=0.05, seg=2)
    j = [(bx, cy, 1.5), (bx, cy, 3.0), (bx + 4.5, cy, 6.5), (bx + 9.5, cy, 6.0), (bx + 10.5, cy, 4.2)]
    for a, b in zip(j, j[1:]):
        p.tube("Module_White", [a, b], 0.32, seg=16)
    for c in j:
        p.sphere("Stainless", 0.45, c, seg=16, rings=10)
    p.cyl("Steel_Dark", 0.5, 0.6, (j[-1][0], j[-1][1], j[-1][2] - 0.9), seg=16)
    module(p, (x1 - 5, cy, 2.4), 5.0, 1.6, "y", hatches=False)  # capture target
    desk_row(p, x0 + 2, x0 + 10, y1 - 2, 0.0, facing=-1, monitors=3)
    railing(p, [(x0 + 1.5, cy - 4), (x1 - 1.5, cy - 4)])


@equip
def lunar(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    import mathutils
    nx, ny = 56, 40

    def h(u, v):
        x, y = x0 + 0.5 + u * (x1 - x0 - 1), y0 + 0.5 + v * (y1 - y0 - 1)
        z = 0.9 * mathutils.noise.noise(mathutils.Vector((x * 0.06, y * 0.06, 0.5)))
        z += 0.12 * mathutils.noise.noise(mathutils.Vector((x * 0.4, y * 0.4, 1.5)))
        for (cx, cy, r) in ((x0 + 14, y0 + 12, 4.0), (x0 + 38, y0 + 26, 6.0), (x0 + 46, y0 + 9, 2.5)):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1.0:
                z -= 1.4 * (1 - d * d) * (r / 4)
            elif d < 1.4:
                z += 0.6 * (1 - (d - 1) / 0.4) * (r / 4)
        edge = min(1.0, min(u, 1 - u, v, 1 - v) * 20)
        return (x, y, 0.04 + max(0.0, z + 0.35) * edge)
    p.sheet("Regolith", h, nx, ny)
    rocks(p, x0 + 25, y0 + 18, 22, 60, 11)
    # lander mockup
    lx, ly = x0 + 30, y0 + 16
    box(p, "Gold_Foil", lx - 2, lx + 2, ly - 2, ly + 2, 1.5, 3.0, bevel=0.1, seg=2)
    p.lathe("Module_White", [(1.6, 3.0), (1.6, 4.6), (1.0, 5.4), (0.0, 5.5)], c=(lx, ly, 0), seg=8)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        p.tube("Stainless", [(lx + 1.8 * math.cos(a), ly + 1.8 * math.sin(a), 2.0),
                             (lx + 3.6 * math.cos(a), ly + 3.6 * math.sin(a), 0.25)], 0.08, seg=8)
        p.cyl("Stainless", 0.4, 0.12, (lx + 3.6 * math.cos(a), ly + 3.6 * math.sin(a), 0.15), seg=16)
    for k in range(8):  # ladder
        box(p, "Stainless", lx - 0.4, lx + 0.4, ly - 2.4, ly - 2.3, 0.4 + k * 0.32, 0.44 + k * 0.32)
    # active gravity-offload gantry spanning the yard
    gz = s.h - 2.0
    for y in (y0 + 2, y1 - 2):
        truss(p, (x0 + 2, y, gz), (x1 - 2, y, gz), 1.4, "Crane_Yellow")
    truss(p, (x0 + 22, y0 + 2, gz - 1.0), (x0 + 22, y1 - 2, gz - 1.0), 1.2, "Crane_Yellow")
    p.cyl("Steel_Rail", 0.02, gz - 3.5, (x0 + 22, y0 + 20, 2.4), seg=6)
    box(p, "Steel_Dark", x0 + 21.5, x0 + 22.5, y0 + 19.5, y0 + 20.5, gz - 2.2, gz - 1.2)
    for k in range(5):  # flags / science stations
        p.cyl("Stainless", 0.03, 1.6, (x1 - 6 - k * 3, y0 + 6, 0.4), seg=6)


@equip
def vr(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(2):
        cx, cy = x0 + 7 + k * 13, (y0 + y1) / 2
        box(p, "Rubber_Mat", cx - 4.5, cx + 4.5, cy - 4.5, cy + 4.5, 0.0, 0.02)
        p.tube("Steel_Dark", [(cx + 5 * math.cos(a), cy + 5 * math.sin(a), 5.5) for a in
                              [2 * math.pi * i / 48 for i in range(49)]], 0.08, seg=6, cap=False)
        for i in range(8):
            a = 2 * math.pi * i / 8
            p.box("Black_Plastic", (0.2, 0.15, 0.12), (cx + 5 * math.cos(a), cy + 5 * math.sin(a), 5.35))
        for i in range(4):
            a = 2 * math.pi * i / 4 + 0.4
            p.cyl("Steel_Dark", 0.06, 5.5, (cx + 5 * math.cos(a), cy + 5 * math.sin(a), 0.0), seg=8)
    desk_row(p, x0 + 2, x1 - 2, y0 + 1.6, 0.0, facing=1, monitors=2)


@equip
def air_bearing(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    box(p, "Epoxy_Black", x0 + 2, x1 - 2, y0 + 2, y1 - 6, 0.0, 0.05)
    for k, (x, y) in enumerate(((x0 + 9, y0 + 9), (x0 + 17, y0 + 13), (x0 + 22, y0 + 7))):
        p.cyl("Stainless", 0.7, 0.15, (x, y, 0.05), seg=24)
        box(p, "Module_White", x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0.2, 1.2, bevel=0.05, seg=2)
        p.cyl("Steel_Dark", 0.18, 0.6, (x + 0.6, y, 0.3), rot=(0, math.pi / 2, 0), seg=12)
    railing(p, [(x0 + 1.5, y1 - 5.5), (x1 - 1.5, y1 - 5.5)])
    desk_row(p, x0 + 3, x1 - 3, y1 - 2.5, 0.0, facing=-1, monitors=2)


@equip
def mission_control(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    # video wall on the west wall
    box(p, "Black_Plastic", x0 + 0.2, x0 + 0.4, y0 + 3, y1 - 3, 1.5, 7.0)
    for i in range(6):
        for j in range(3):
            y = y0 + 3.2 + i * (y1 - y0 - 6.4) / 6
            box(p, ["Screen_On", "Screen_Map", "Screen_On"][j], x0 + 0.42, x0 + 0.45, y + 0.05,
                y + (y1 - y0 - 6.4) / 6 - 0.05, 1.7 + j * 1.75, 3.35 + j * 1.75)
    # four tiered rows of curved consoles facing the wall
    for r in range(4):
        x = x0 + 7 + r * 5.5
        z = r * 0.45
        if z > 0:
            box(p, "Carpet_Tile", x - 2.0, x1 - 1, y0 + 1, y1 - 1, 0.0, z)
        box(p, "Desk_Top", x - 0.5, x + 0.5, y0 + 4, y1 - 4, z + 0.75, z + 0.78)
        box(p, "Desk_Body", x - 0.45, x + 0.45, y0 + 4.05, y1 - 4.05, z, z + 0.75)
        n = int((y1 - y0 - 8) / 1.6)
        for k in range(n):
            y = y0 + 4.8 + k * 1.6
            monitor(p, x - 0.15, y - 0.32, z + 0.78, math.pi / 2)
            monitor(p, x - 0.15, y + 0.32, z + 0.78, math.pi / 2)
            stool_chair(p, x + 1.0, y, -math.pi / 2)


@equip
def analytics(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(4):
        desk_row(p, x0 + 2, x1 - 9, y0 + 4 + k * 5.5, 0.0, facing=-1 if k % 2 else 1, monitors=2)
    # glass meeting room
    mx0 = x1 - 7.5
    for a, b, c, d in ((mx0, mx0 + 0.05, y0 + 2, y0 + 12), (mx0, x1 - 0.5, y0 + 12, y0 + 12.05)):
        box(p, "Glass", a, b, c, d, 0.0, 3.0)
    bench_table(p, mx0 + 3.5, y0 + 7, 4.0, 1.6, 0.75)
    for k in range(4):
        stool_chair(p, mx0 + 2.0 + k * 1.0, y0 + 5.8, 0.0)
        stool_chair(p, mx0 + 2.0 + k * 1.0, y0 + 8.2, math.pi)
    box(p, "Screen_Map", x1 - 0.45, x1 - 0.4, y0 + 4, y0 + 10, 1.0, 2.6)


@equip
def auditorium(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    box(p, "Wood_Stage", x0 + 1, x1 - 1, y0 + 1, y0 + 6, 0.0, 0.6)
    box(p, "Screen_On", x0 + 4, x1 - 4, y0 + 0.4, y0 + 0.5, 2.0, 7.5)
    for r in range(10):
        y = y0 + 9 + r * 2.1
        z = r * 0.35
        if r:
            box(p, "Carpet_Tile", x0 + 1, x1 - 1, y - 1.05, y1 - 1, 0.0, z)
        for k in range(int((x1 - x0 - 4) / 0.62)):
            x = x0 + 2 + k * 0.62
            if abs(x - (x0 + x1) / 2) < 0.8:
                continue  # centre aisle
            p.box("Seat_Red", (0.52, 0.5, 0.08), (x, y, z + 0.45), bevel=0.03, seg=2)
            p.box("Seat_Red", (0.52, 0.08, 0.6), (x, y + 0.25, z + 0.75), bevel=0.03, seg=2)


@equip
def classroom(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    box(p, "Whiteboard", x0 + 2, x1 - 2, y1 - 0.4, y1 - 0.35, 1.0, 2.2)
    for r in range(6):
        for c in range(2):
            x = x0 + 2.8 + c * ((x1 - x0) / 2)
            y = y1 - 4.5 - r * 4.2
            bench_table(p, x, y, (x1 - x0) / 2 - 2.0, 0.6, 0.75)
            for k in range(int(((x1 - x0) / 2 - 2.0) / 0.9)):
                stool_chair(p, x - ((x1 - x0) / 2 - 2.0) / 2 + 0.45 + k * 0.9, y - 0.75, math.pi)


@equip
def server(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(5):
        x = x0 + 1.5 + k * 1.2
        if x > x1 - 1:
            break
        for j in range(int((y1 - y0 - 4) / 0.65)):
            y = y0 + 2 + j * 0.65
            box(p, "Rack_Black", x - 0.3, x + 0.3, y, y + 0.6, 0.0, 2.1)
            for led in range(6):
                box(p, "LED_Green", x - 0.31, x - 0.305, y + 0.1, y + 0.13, 0.3 + led * 0.3, 0.32 + led * 0.3)


@equip
def gym(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(6):  # treadmills (one with a harness frame, like the station's)
        x, y = x0 + 2.5 + k * 2.2, y1 - 3
        box(p, "Black_Plastic", x - 0.45, x + 0.45, y - 1.0, y + 1.0, 0.0, 0.25)
        box(p, "Rubber_Mat", x - 0.38, x + 0.38, y - 0.9, y + 0.8, 0.25, 0.27)
        for sx in (-1, 1):
            p.tube("Steel_Rail", [(x + sx * 0.42, y + 0.9, 0.25), (x + sx * 0.42, y + 0.8, 1.2)], 0.03, seg=6)
        p.box("Screen_On", (0.6, 0.06, 0.35), (x, y + 0.85, 1.35), rot=(0.4, 0, 0))
    for k in range(3):  # squat racks
        x, y = x0 + 3 + k * 5, y0 + 4
        for sx in (-1, 1):
            for sy in (-1, 1):
                box(p, "Steel_Dark", x + sx * 0.6 - 0.04, x + sx * 0.6 + 0.04, y + sy * 0.6 - 0.04, y + sy * 0.6 + 0.04,
                    0.0, 2.3)
        p.tube("Stainless", [(x - 1.1, y - 0.6, 1.4), (x + 1.1, y - 0.6, 1.4)], 0.015, seg=6)
        for sx in (-1, 1):
            p.cyl("Black_Plastic", 0.22, 0.06, (x + sx * 0.95, y - 0.6, 1.4), rot=(0, math.pi / 2, 0), seg=20)
        box(p, "Rubber_Mat", x - 1.3, x + 1.3, y - 1.3, y + 1.3, 0.0, 0.03)
    for k in range(4):  # rowers and bikes
        x, y = x1 - 3, y0 + 3 + k * 3
        box(p, "Steel_Dark", x - 1.2, x + 1.2, y - 0.12, y + 0.12, 0.0, 0.3)
        p.cyl("Black_Plastic", 0.25, 0.15, (x + 1.1, y, 0.4), rot=(math.pi / 2, 0, 0), seg=20)
    box(p, "Mirror_Wall", x0 + 0.2, x0 + 0.25, y0 + 2, y1 - 2, 0.3, 2.4)
    rack = [(x0 + 18, y0 + 12 + k * 0.4) for k in range(10)]
    for x, y in rack:
        p.cyl("Steel_Dark", 0.08, 0.3, (x, y, 0.8), rot=(0, math.pi / 2, 0), seg=10)


def hospital_bed(p, x, y, yaw=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    p.box("Steel_Rail", (0.95, 2.1, 0.1), (x, y, 0.55), rot=(0, 0, yaw))
    p.softbox("Bedding_White", (0.9, 2.0, 0.18), (x, y, 0.69), rot=(0, 0, yaw), round_=0.3)
    p.softbox("Bedding_White", (0.6, 0.35, 0.12), (x - s * 0.8, y + c * 0.8, 0.82), rot=(0, 0, yaw), round_=0.6)
    p.box("Steel_Rail", (0.95, 0.05, 0.6), (x - s * 1.05, y + c * 1.05, 0.85), rot=(0, 0, yaw))
    for dx in (-0.4, 0.4):
        for dy in (-0.95, 0.95):
            p.cyl("Steel_Rail", 0.025, 0.5, (x + c * dx - s * dy, y + s * dx + c * dy, 0.05), seg=6)
    p.cyl("Steel_Rail", 0.015, 1.8, (x + c * 0.6 - s * 0.9, y + s * 0.6 + c * 0.9, 0.0), seg=6)  # IV pole


@equip
def recovery(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(6):
        hospital_bed(p, x0 + 2.5 + k * 3.6, y1 - 2.0)
        box(p, "Curtain_Blue", x0 + 4.3 + k * 3.6, x0 + 4.33 + k * 3.6, y1 - 3.5, y1 - 0.2, 0.3, 2.3)
    for sx in (-1, 1):  # parallel bars
        p.tube("Stainless", [(x0 + 4, y0 + 6 + sx * 0.35, 0.95), (x0 + 10, y0 + 6 + sx * 0.35, 0.95)], 0.025, seg=8)
        for k in range(3):
            p.cyl("Stainless", 0.025, 0.95, (x0 + 4 + k * 3, y0 + 6 + sx * 0.35, 0.0), seg=6)
    for k in range(3):  # treatment plinths
        box(p, "Vinyl_Pad", x0 + 14 + k * 3, x0 + 15 + k * 3, y0 + 4, y0 + 6, 0.65, 0.75)
        box(p, "Steel_Dark", x0 + 14.2 + k * 3, x0 + 14.8 + k * 3, y0 + 4.2, y0 + 5.8, 0.0, 0.65)
    box(p, "Pool_Water", x1 - 8, x1 - 2, y0 + 2, y0 + 7, 0.0, 1.0)  # hydrotherapy tank


@equip
def medical(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(4):  # exam bays with partitions
        x = x0 + 2.5 + k * 4.4
        box(p, "Panel_White", x + 2.0, x + 2.1, y1 - 5, y1 - 0.2, 0.0, 2.4)
        box(p, "Vinyl_Pad", x - 0.4, x + 0.4, y1 - 3.2, y1 - 1.2, 0.75, 0.85)
        box(p, "Cabinet_Med", x - 1.5, x + 1.5, y1 - 0.65, y1 - 0.2, 0.0, 0.9)
        monitor(p, x + 1.0, y1 - 0.5, 0.9, 0.0)
    box(p, "Desk_Top", x0 + 3, x1 - 3, y0 + 8, y0 + 9, 1.05, 1.1)  # nurse station
    box(p, "Desk_Body", x0 + 3, x1 - 3, y0 + 8.1, y0 + 8.9, 0.0, 1.05)
    for k in range(5):
        stool_chair(p, x0 + 4 + k * 2.5, y0 + 10, math.pi)
    box(p, "Chamber_Grey", x1 - 6, x1 - 1, y0 + 2, y0 + 6, 0.0, 2.2)  # MRI/scan room box
    p.cyl("Module_White", 1.0, 1.6, (x1 - 3.5, y0 + 4, 0.2), rot=(0, math.pi / 2, 0), seg=32)


@equip
def isolation(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 2
    p.cyl("Module_White", 4.5, 7.5, (cx, cy, 0.5), seg=48)  # two-deck habitat
    p.lathe("Module_White", [(4.5, 8.0), (3.5, 9.2), (0.0, 9.6)], c=(cx, cy, 0), seg=48, cap0=False)
    p.cyl("Steel_Dark", 4.6, 0.5, (cx, cy, 0.0), seg=48)
    for k in range(6):
        a = 2 * math.pi * k / 6
        p.cyl("Visor", 0.35, 0.15, (cx + 4.45 * math.cos(a), cy + 4.45 * math.sin(a), 5.6),
              rot=(0, math.pi / 2, a), seg=20)
    box(p, "Module_White", cx - 1.5, cx + 1.5, cy - 7.5, cy - 4.2, 0.5, 3.5, bevel=0.1, seg=2)  # airlock
    box(p, "Steel_Dark", cx - 0.6, cx + 0.6, cy - 7.55, cy - 7.5, 0.7, 2.7)
    box(p, "Grating", cx - 2.5, cx + 2.5, cy - 9, cy - 7.5, 0.0, 0.5)
    desk_row(p, x0 + 2, x0 + 10, y0 + 2.0, 0.0, facing=1, monitors=3)  # mission support desk


@equip
def quarters(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(int((y1 - y0 - 2) / 4.0)):  # crew rooms along a central aisle
        y = y0 + 1 + k * 4.0
        for side, (a, b) in enumerate(((x0, x0 + 6), (x1 - 6, x1))):
            box(p, "Panel_White", a, b, y, y + 0.1, 0.0, 2.8)
            box(p, "Panel_White", (b if side == 0 else a) - 0.05, (b if side == 0 else a) + 0.05, y, y + 2.6, 0.0, 2.8)
            box(p, "Bedding_White", a + 0.3 if side == 0 else b - 2.3, a + 2.3 if side == 0 else b - 0.3, y + 0.3,
                y + 1.3, 0.3, 0.6)
            box(p, "Desk_Top", a + 3.5 if side == 0 else b - 5.0, a + 5.0 if side == 0 else b - 3.5, y + 2.6, y + 3.5,
                0.72, 0.75)


@equip
def cafeteria(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    box(p, "Stainless", x1 - 4, x1 - 2.5, y0 + 3, y1 - 3, 0.0, 0.95)  # serving line
    box(p, "Glass", x1 - 3.9, x1 - 3.85, y0 + 3, y1 - 3, 0.95, 1.5)
    for i in range(5):
        for j in range(5):
            x, y = x0 + 3 + i * 5, y0 + 3.5 + j * 5
            p.cyl("Desk_Top", 0.75, 0.04, (x, y, 0.72), seg=28)
            p.cyl("Steel_Rail", 0.04, 0.72, (x, y, 0.0), seg=8)
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                stool_chair(p, x + 1.15 * math.cos(a), y + 1.15 * math.sin(a), a + math.pi / 2,
                            mat=["Seat_Red", "Fabric_Navy"][(i + j) % 2])
    for k in range(4):
        F(fu.plant, "Plant", s, x0 + 1, y0 + 2 + k * 8, 0, "fiddle", 1.2, 40 + k)


@equip
def kitchen(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(3):
        y = y0 + 4 + k * 7
        box(p, "Stainless", x0 + 3, x1 - 3, y - 0.5, y + 0.5, 0.0, 0.92)
        box(p, "Stainless", x0 + 3, x1 - 3, y - 0.6, y + 0.6, 2.4, 2.8)  # hoods
    box(p, "Stainless", x1 - 1.2, x1 - 0.3, y0 + 2, y1 - 2, 0.0, 2.1)  # walk-in fridges


@equip
def lounge(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(3):
        x, y = x0 + 5 + k * 6, y0 + 8
        F(fu.sofa, "Sofa", s, x, y - 1.6, 0, 8.0, 3.6)
        F(fu.coffee_table, "CoffeeTable", s, x, y, 0, 5.0, 2.5)
        F(fu.armchair, "Armchair", s, x - 2.2, y + 1.0, 1.5, "Fabric_Mustard")
    for k in range(7):
        F(fu.bookshelf, "Bookshelf", s, x0 + 2 + k * 2.8, y1 - 0.5, 0, 9.0, 8.0, seed=60 + k)
    for k in range(3):
        F(fu.plant, "Plant", s, x1 - 1.2, y0 + 3 + k * 8, 0, "fiddle", 1.2, 70 + k)
    box(p, "Screen_On", x1 - 0.4, x1 - 0.35, y0 + 14, y0 + 18, 1.0, 3.2)


@equip
def offices(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for r in range(4):
        for c in range(2):
            x = x0 + 3.5 + c * 9
            y = y0 + 4 + r * 7
            F(fu.desk, "Desk", s, x - 1.6, y, 0, 6.0, 2.8)
            F(fu.desk, "Desk", s, x + 1.6, y, 0, 6.0, 2.8)
            F(fu.office_chair, "OfficeChair", s, x - 1.6, y + 0.9, 2)
            F(fu.office_chair, "OfficeChair", s, x + 1.6, y + 0.9, 2)
    for k in range(4):
        F(fu.plant, "Plant", s, x1 - 1.0, y0 + 3 + k * 7, 0, "snake", 1.2, 80 + k)


@equip
def workshop(s):
    p = R(s)
    x0, x1, y0, y1 = s.rect
    for k in range(4):
        bench_table(p, x0 + 4, y0 + 4 + k * 6, 4.0, 1.2, 0.95)
    for k in range(3):  # CNC / machine tools
        box(p, "Machine_Green", x1 - 5, x1 - 1.5, y0 + 3 + k * 8, y0 + 7 + k * 8, 0.0, 2.2, bevel=0.08, seg=2)
        box(p, "Visor", x1 - 5.02, x1 - 4.98, y0 + 4 + k * 8, y0 + 6 + k * 8, 1.0, 1.9)
    for k in range(5):
        box(p, "Pegboard", x0 + 0.05, x0 + 0.1, y0 + 2 + k * 6, y0 + 6 + k * 6, 1.0, 2.4)
    for lvl in range(3):
        box(p, "Steel_Dark", x0 + 7, x1 - 6, y1 - 2.5, y1 - 0.8, lvl * 2.0, lvl * 2.0 + 0.1)
        box(p, "Crate", x0 + 7.5, x0 + 9, y1 - 2.3, y1 - 1, lvl * 2.0 + 0.1, lvl * 2.0 + 1.2)


def rocket(p, x, y, scale=1.0):
    """A generic two-stage launch vehicle with a crew capsule and escape tower."""
    s_ = scale
    p.cyl("Steel_Dark", 3.6 * s_, 1.2 * s_, (x, y, 0.0), seg=40)  # plinth
    p.lathe("Module_White", [(2.0 * s_, 1.2 * s_), (2.0 * s_, 13.0 * s_), (1.7 * s_, 14.0 * s_), (1.7 * s_, 20.0 * s_),
                             (1.75 * s_, 20.4 * s_), (1.2 * s_, 22.6 * s_), (0.5 * s_, 23.4 * s_), (0.0, 23.6 * s_)],
            c=(x, y, 0), seg=40)
    for z0, z1 in ((4.0, 5.2), (11.0, 12.2), (17.0, 17.6)):
        p.lathe("Steel_Dark", [(2.03 * s_ if z0 < 13 else 1.73 * s_, z0 * s_), (2.03 * s_ if z0 < 13 else 1.73 * s_,
                                                                           z1 * s_)], c=(x, y, 0), seg=40,
                cap0=False, cap1=False)
    for k in range(4):  # fins and engine bells
        a = k * math.pi / 2 + math.pi / 4
        p.box("Steel_Dark", (0.12 * s_, 1.6 * s_, 2.6 * s_), (x + 2.6 * s_ * math.cos(a), y + 2.6 * s_ * math.sin(a),
                                                              2.6 * s_), rot=(0, 0, a))
        p.lathe("Stainless", [(0.25 * s_, 1.2 * s_), (0.6 * s_, 0.2 * s_)], c=(x + 0.9 * s_ * math.cos(a),
                                                                             y + 0.9 * s_ * math.sin(a), 0), seg=16,
                cap0=False, cap1=False)
    p.cyl("Safety_Yellow", 0.06 * s_, 3.0 * s_, (x, y, 23.4 * s_), seg=8)  # escape tower
    for k in range(3):
        a = 2 * math.pi * k / 3
        p.tube("Safety_Yellow", [(x + 0.5 * s_ * math.cos(a), y + 0.5 * s_ * math.sin(a), 22.9 * s_),
                                 (x, y, 25.0 * s_)], 0.04 * s_, seg=5)


@equip
def lobby(s):
    """The dome rotunda: a launch vehicle under the oculus, a ring reception desk, benches and
    planters in rings, a curved mission-patch wall and a capsule on display."""
    p = R(s)
    cx, cy, r = s.circle
    rocket(p, cx, cy + 2.0)
    # reception: an arc of desk facing the entrance
    pts = [(cx + 9.0 * math.cos(a), cy - 2 + 9.0 * math.sin(a)) for a in
           [math.radians(-130 + 80 * k / 16) for k in range(17)]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        m = ((x0 + x1) / 2, (y0 + y1) / 2)
        ang = math.atan2(y1 - y0, x1 - x0)
        ln = math.hypot(x1 - x0, y1 - y0) + 0.02
        p.box("Desk_Front", (ln, 0.8, 1.1), (m[0], m[1], 0.55), rot=(0, 0, ang))
        p.box("Terrazzo", (ln, 1.0, 0.05), (m[0], m[1], 1.12), rot=(0, 0, ang))
    # curved mission-patch wall on the west side
    rnd = random.Random(4)
    for k in range(13):
        a = math.radians(150 + k * 5)
        x, y = cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a)
        p.box("Feature_Wall", (2.4, 0.3, 6.0), (x, y, 3.2), rot=(0, 0, a + math.pi / 2))
        for j in range(3):
            nx, ny = math.cos(a), math.sin(a)
            p.cyl(rnd.choice(["Patch_Blue", "Patch_Red", "Patch_Gold"]), 0.65, 0.05,
                  (x + nx * 0.18, y + ny * 0.18, 1.8 + j * 1.6), rot=(0, math.pi / 2, a), seg=24)
    # ring of benches and planters
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        if abs(math.sin(a) + 1) < 0.3:
            continue  # keep the entrance axis clear
        F(fu.bench, "Bench", s, cx + 13 * math.cos(a), cy + 13 * math.sin(a), (a + math.pi / 2) / (math.pi / 2), 14.0)
    for k in range(14):
        a = 2 * math.pi * k / 14
        if abs(math.sin(a) + 1) < 0.25 or abs(math.sin(a) - 1) < 0.15:
            continue
        F(fu.plant, "Plant", s, cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a), 0, "fiddle", 1.7, 90 + k)
    capsule(p, cx + 15, cy - 10, 0.6, 2.2, 2.9)
    p.cyl("Steel_Dark", 3.0, 0.6, (cx + 15, cy - 10, 0.0), seg=40)


def build(log=print):
    for s in plan.SPACES:
        fn = EQUIP.get(s.equip or ("lobby" if s.id == "Lobby" else ""))
        if fn:
            fn(s)
    log(f"[tc] equipment placed in {sum(1 for s in plan.SPACES if s.equip or s.id == 'Lobby')} rooms")
