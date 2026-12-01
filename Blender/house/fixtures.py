"""
Light fixtures. Each is a modelled object AND registers real lights (core.LIGHTS), which the
build turns into Blender lights and lists in the manifest so Roblox PointLights/SpotLights can be
placed at the same spots.

Energies are in Blender watts at stud scale (a stud is ~0.28 m, so a room is ~3.5x larger than its
real size in Blender's eyes; the numbers are tuned by eye for the renders).
"""

import math

from .core import Piece

WARM = (1.0, 0.78, 0.55)  # ~2700 K
SOFT = (1.0, 0.84, 0.66)  # ~3000 K
DAY = (1.0, 0.93, 0.85)  # ~4000 K


def _face_rot(face):
    axis, _, sign = face
    ox, oy = (0.0, float(sign)) if axis == "y" else (float(sign), 0.0)
    return math.atan2(oy, ox) + math.pi / 2


def lantern(layer, pos, face, room):
    """Wall coach lantern: back plate, arm, tapered glass box, candle bulb."""
    p = Piece("LIGHT_Lantern", layer, pos, _face_rot(face), kind="Fixture", room=room)
    p.box("Metal_Black", (0.7, 0.12, 1.3), (0, -0.06, 0), bevel=0.04, seg=2)
    p.tube("Metal_Black", [(0, -0.1, -0.2), (0, -0.5, -0.2), (0, -0.75, 0.0)], 0.07, seg=8)
    cy = -0.95
    p.box("Metal_Black", (0.75, 0.75, 0.12), (0, cy, -0.75), bevel=0.03, seg=2)
    p.lathe("Metal_Black", [(0.55, 0.0), (0.6, 0.05), (0.15, 0.5), (0.08, 0.7), (0.0, 0.75)], (0, cy, 0.75), seg=4,
            rot=(0, 0, math.pi / 4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box("Metal_Black", (0.07, 0.07, 1.5), (sx * 0.33, cy + sy * 0.33, 0.0), taper=1.1)
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        size = (0.04, 0.62, 1.4) if sx else (0.62, 0.04, 1.4)
        p.box("Glass", size, (sx * 0.32, cy + sy * 0.32, 0.0))
    p.cyl("Trim", 0.08, 0.35, (0, cy, -0.68), seg=10)
    p.sphere("Bulb", 0.09, (0, cy, -0.22), scale=(1, 1, 1.8), seg=10, rings=6)
    p.light("Lantern", (0, cy, -0.2), 60, WARM, radius=0.1)
    return p


def flush_light(layer, pos, room, small=False, energy=None):
    """Ceiling flush mount: brushed ring + frosted glass dome."""
    p = Piece("LIGHT_Flush", layer, pos, 0.0, kind="Fixture", room=room)
    r = 0.9 if small else 1.3
    p.lathe("Brass" if not small else "Metal_Black", [(r * 0.5, 0.0), (r * 0.55, -0.08), (r * 0.5, -0.12)], seg=24,
            cap1=False)
    p.lathe("Frosted_Globe", [(r, -0.1), (r * 0.95, -0.3), (r * 0.7, -0.55), (r * 0.3, -0.68), (0.0, -0.7)], seg=28,
            cap0=False)
    p.cyl("Brass", 0.08, 0.15, (0, 0, -0.85), seg=10)
    p.light("Flush", (0, 0, -0.9), energy or (120 if small else 260), SOFT, radius=r * 0.6)
    return p


def recessed(layer, pos, room, energy=180):
    p = Piece("LIGHT_Can", layer, pos, 0.0, kind="Fixture", room=room)
    p.lathe("Trim", [(0.55, 0.0), (0.55, -0.04), (0.42, -0.06), (0.38, 0.05)], seg=20, cap0=False, cap1=False)
    p.cyl("Bulb_Cool", 0.34, 0.03, (0, 0, 0.02), seg=20)
    p.light("Can", (0, 0, -0.15), energy, SOFT, kind="SPOT", radius=0.25, spot=math.radians(115), blend=0.7)
    return p


def pendant(layer, pos, room, drop=3.5, style="dome", energy=110):
    """Hanging pendant: canopy, cord, metal dome (white inside) or glass globe, bulb."""
    p = Piece("LIGHT_Pendant", layer, pos, 0.0, kind="Fixture", room=room)
    p.lathe("Metal_Black", [(0.4, 0.0), (0.42, -0.06), (0.15, -0.25), (0.05, -0.3)], seg=18, cap1=False)
    p.tube("Black_Plastic", [(0, 0, -0.25), (0, 0, -drop)], 0.03, seg=6)
    z = -drop
    if style == "dome":
        p.lathe("Metal_Black", [(0.1, z), (0.25, z - 0.1), (0.55, z - 0.4), (0.95, z - 1.0), (1.05, z - 1.15)], seg=28,
                cap0=True, cap1=False)
        p.lathe("Paint_White", [(1.02, z - 1.15), (0.92, z - 1.02), (0.52, z - 0.43), (0.22, z - 0.14), (0.05, z - 0.1)],
                seg=28, cap0=False, cap1=True)
        p.sphere("Bulb", 0.22, (0, 0, z - 0.6), seg=12, rings=8)
        p.light("Pendant", (0, 0, z - 0.75), energy, WARM, kind="SPOT", radius=0.2, spot=math.radians(120), blend=0.5)
        p.light("PendantFill", (0, 0, z - 0.4), energy * 0.25, WARM, radius=0.2)
    else:  # seeded glass globe
        p.lathe("Brass", [(0.12, z), (0.18, z - 0.12)], seg=14)
        p.sphere("Glass", 0.75, (0, 0, z - 0.85), seg=24, rings=14)
        p.sphere("Bulb", 0.16, (0, 0, z - 0.85), scale=(1, 1, 1.4), seg=12, rings=8)
        p.light("Globe", (0, 0, z - 0.85), energy, WARM, radius=0.15)
    return p


def chandelier(layer, pos, room, arms=6, energy=60):
    p = Piece("LIGHT_Chandelier", layer, pos, 0.0, kind="Fixture", room=room)
    p.lathe("Brass", [(0.5, 0.0), (0.52, -0.06), (0.15, -0.3), (0.05, -0.35)], seg=20, cap1=False)
    p.tube("Brass", [(0, 0, -0.3), (0, 0, -2.2)], 0.05, seg=8)
    zc = -3.4
    p.lathe("Brass", [(0.08, -2.2), (0.25, -2.6), (0.15, -3.0), (0.3, zc), (0.12, zc - 0.5), (0.02, zc - 0.8)], seg=16)
    for i in range(arms):
        a = 2 * math.pi * i / arms
        c, s = math.cos(a), math.sin(a)
        pts = [(0.25 * c, 0.25 * s, zc), (0.9 * c, 0.9 * s, zc - 0.35), (1.6 * c, 1.6 * s, zc - 0.2),
               (1.85 * c, 1.85 * s, zc + 0.3)]
        p.tube("Brass", pts, 0.05, seg=8)
        x, y = 1.85 * c, 1.85 * s
        p.lathe("Brass", [(0.05, zc + 0.3), (0.22, zc + 0.42), (0.2, zc + 0.48), (0.12, zc + 0.45)], (x, y, 0), seg=14)
        p.cyl("Paint_White", 0.08, 0.6, (x, y, zc + 0.45), seg=10)
        p.sphere("Bulb", 0.08, (x, y, zc + 1.15), scale=(1, 1, 2.0), seg=10, rings=6)
        p.light(f"Candle{i}", (x, y, zc + 1.15), energy, WARM, radius=0.06)
    return p


def ceiling_fan(layer, pos, room, energy=220, blade_mat="Wood_Walnut"):
    p = Piece("LIGHT_Fan", layer, pos, 0.0, kind="Fixture", room=room)
    p.lathe("Brass", [(0.45, 0.0), (0.45, -0.1), (0.2, -0.35), (0.08, -0.4)], seg=20, cap1=False)
    p.tube("Brass", [(0, 0, -0.35), (0, 0, -1.4)], 0.07, seg=8)
    p.lathe("Brass", [(0.2, -1.4), (0.75, -1.6), (0.8, -1.9), (0.7, -2.1), (0.3, -2.2)], seg=28)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        c, s = math.cos(a), math.sin(a)
        p.tube("Brass", [(0.6 * c, 0.6 * s, -1.95), (1.4 * c, 1.4 * s, -1.9)], 0.05, seg=6)
        p.box(blade_mat, (3.6, 0.9, 0.06), (3.1 * c, 3.1 * s, -1.88), rot=(0.12, 0, a), bevel=0.03, seg=2)
    p.lathe("Frosted_Globe", [(0.55, -2.2), (0.55, -2.35), (0.42, -2.6), (0.0, -2.68)], seg=24, cap0=False)
    p.light("Fan", (0, 0, -2.75), energy, SOFT, radius=0.4)
    return p


def vanity_bar(layer, pos, face, room, n=3, span=4.0):
    p = Piece("LIGHT_Vanity", layer, pos, _face_rot(face), kind="Fixture", room=room)
    p.box("Chrome", (span, 0.15, 0.4), (0, -0.07, 0), bevel=0.06, seg=3)
    for i in range(n):
        x = -span / 2 + span * (i + 0.5) / n
        p.tube("Chrome", [(x, -0.1, 0), (x, -0.45, 0.0), (x, -0.55, 0.15)], 0.04, seg=8)
        p.lathe("Chrome", [(0.12, 0.15), (0.16, 0.25)], (x, -0.55, 0), seg=14)
        p.sphere("Frosted_Globe", 0.38, (x, -0.55, 0.6), seg=18, rings=10)
        p.light(f"Vanity{i}", (x, -0.55, 0.6), 55, DAY, radius=0.3)
    return p


def table_lamp(layer, pos, room, rot=0.0, base="Pot_Ceramic", h=3.2, shade_r=(0.95, 0.7), energy=75):
    p = Piece("LIGHT_TableLamp", layer, pos, rot, kind="Fixture", room=room)
    hb = h * 0.45
    p.lathe(base, [(0.35, 0.0), (0.4, 0.05), (0.55, hb * 0.3), (0.5, hb * 0.65), (0.2, hb * 0.9), (0.12, hb)], seg=24)
    p.cyl("Brass", 0.06, h * 0.35, (0, 0, hb), seg=8)
    p.cyl("Brass", 0.1, 0.25, (0, 0, hb + h * 0.33), seg=10)
    rb, rt = shade_r
    z0, z1 = h * 0.62, h * 1.02
    p.lathe("Lampshade", [(rb, z0), (rt, z1)], seg=32, cap0=False, cap1=False)
    p.solidify = 0.0
    p.tube("Brass", [(-rt * 0.9, 0, z1 - 0.05), (0, 0, z1 + 0.05), (rt * 0.9, 0, z1 - 0.05)], 0.02, seg=6, cap=False)
    p.sphere("Brass", 0.07, (0, 0, z1 + 0.12), seg=10, rings=6)
    p.sphere("Bulb", 0.17, (0, 0, z0 + 0.25), scale=(1, 1, 1.3), seg=12, rings=8)
    p.light("Lamp", (0, 0, z0 + 0.25), energy, WARM, radius=0.15)
    return p


def floor_lamp(layer, pos, room, rot=0.0, energy=110):
    p = Piece("LIGHT_FloorLamp", layer, pos, rot, kind="Fixture", room=room)
    p.lathe("Metal_Black", [(0.75, 0.0), (0.75, 0.08), (0.6, 0.14), (0.12, 0.2)], seg=28)
    p.cyl("Brass", 0.07, 5.6, (0, 0, 0.15), seg=10)
    for z in (1.8, 3.6):
        p.cyl("Brass", 0.1, 0.12, (0, 0, z), seg=10)
    p.lathe("Lampshade", [(1.15, 5.2), (1.0, 6.6)], seg=32, cap0=False, cap1=False)
    p.sphere("Bulb", 0.2, (0, 0, 5.7), scale=(1, 1, 1.3), seg=12, rings=8)
    p.light("FloorLamp", (0, 0, 5.7), energy, WARM, radius=0.2)
    return p


def desk_lamp(layer, pos, room, rot=0.0):
    p = Piece("LIGHT_DeskLamp", layer, pos, rot, kind="Fixture", room=room)
    p.cyl("Metal_Black", 0.45, 0.12, seg=24)
    p.tube("Metal_Black", [(0, 0.1, 0.1), (0, 0.25, 1.4)], 0.05, seg=8)
    p.sphere("Brass", 0.08, (0, 0.25, 1.4), seg=8, rings=6)
    p.tube("Metal_Black", [(0, 0.25, 1.4), (0, -0.7, 1.85)], 0.05, seg=8)
    p.lathe("Metal_Black", [(0.1, 0.0), (0.18, -0.1), (0.4, -0.5)], (0, -0.85, 1.9), seg=20, cap0=True, cap1=False,
            rot=(0.5, 0, 0))
    p.sphere("Bulb", 0.1, (0, -0.95, 1.7), seg=10, rings=6)
    p.light("DeskLamp", (0, -0.95, 1.65), 70, DAY, kind="SPOT", radius=0.08, spot=math.radians(80), blend=0.4)
    return p


def strip(layer, x0, x1, y0, y1, z, room, energy=25, along="x"):
    """Under-cabinet LED strip: thin glowing bar + an area light aimed down."""
    p = Piece("LIGHT_Strip", layer, ((x0 + x1) / 2, (y0 + y1) / 2, z), 0.0, kind="Fixture", room=room)
    p.box("Glow_Strip", (x1 - x0, y1 - y0, 0.05))
    p.light("Strip", (0, 0, -0.05), energy, SOFT, kind="AREA", size=(x1 - x0, y1 - y0))
    return p
