"""
The building: foundation, hollow walls (siding outside, each room's paint inside, baseboards and
crown moulding), double-hung windows with grilles and louvred shutters, hinged doors (separate
objects, pivot on the hinge), the staircase and landing balustrade, roof with fascia, soffits,
gutters and downspouts, the chimney, front porch, two-car garage and back patio.
"""

import math

from . import fixtures
from .core import (BACK, BASE, CEIL0, CEIL1, D, DOOR_H, EXT, F0, F1, FLOOR, FRONT, GRISE, GTOP, GX0, GX1, GY0,
                   GY1, IN_X, IN_Y, LEFT, OVER, RIGHT, RISE, ROOMS, SILL0, SILL1, STAIR_N, STAIR_RISE, STAIR_RUN,
                   STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1, TOP, W, Piece, fpt, paint_at, ring, room_segments, wall,
                   wall_box)

WINDOWS = []  # (face, u, sill, w, h, floor) for curtains
CHIMNEY_Y = -7.0
DOORS = []
OPENINGS = []  # interior doorways (with or without a leaf), for the walkability check


# ---------------------------------------------------------------------------------------------
# windows and doors
# ---------------------------------------------------------------------------------------------
def window(p, face, u, sill, floor, w=4.5, h=6.0, shutters=True, grille=(3, 2), frosted=False, curtains=True):
    p = Piece("Window", p.layer, kind="Window")
    zc = sill + h / 2
    glass = "Glass_Frosted" if frosted else "Glass"
    # outside: flat casing, frieze + drip cap head, sloped sill with apron
    ring(p, "Trim", face, u, zc, w, h, 0.55, 0.22, 0.11, bottom=False, bevel=0.02)
    wall_box(p, "Trim", face, u, sill + h + 0.75, w + 1.8, 0.4, 0.4, 0.2, bevel=0.05, seg=2)
    wall_box(p, "Trim", face, u, sill + h + 1.0, w + 2.1, 0.6, 0.12, 0.28, bevel=0.03, seg=2)
    wall_box(p, "Trim", face, u, sill - 0.12, w + 1.7, 0.95, 0.24, 0.3, bevel=0.05, seg=2, tilt=0.08)
    wall_box(p, "Trim", face, u, sill - 0.5, w + 1.1, 0.18, 0.5, 0.09)
    # jamb liners hide the cut wall
    for s in (-1, 1):
        wall_box(p, "Trim", face, u + s * (w / 2 - 0.05), zc, 0.1, EXT, h, -EXT / 2)
    for z in (sill + 0.05, sill + h - 0.05):
        wall_box(p, "Trim", face, u, z, w, EXT, 0.1, -EXT / 2)
    # two sashes: lower (inner track) and upper (outer track), each glazed with a grille
    sw = w - 0.2
    for z0, z1, o in ((sill + 0.1, zc + 0.12, -0.5), (zc - 0.12, sill + h - 0.1, -0.3)):
        sh, szc = z1 - z0, (z0 + z1) / 2
        gw, gh = sw - 0.5, sh - 0.5
        ring(p, "Trim", face, u, szc, gw, gh, 0.25, 0.16, o, bevel=0.02)
        wall_box(p, glass, face, u, szc, gw, 0.04, gh, o)
        if grille and not frosted:
            gx, gz = grille
            for i in range(1, gx):
                wall_box(p, "Trim", face, u - gw / 2 + gw * i / gx, szc, 0.07, 0.11, gh, o)
            for j in range(1, gz):
                wall_box(p, "Trim", face, u, szc - gh / 2 + gh * j / gz, gw, 0.11, 0.07, o)
    wall_box(p, "Brass", face, u, zc + 0.12, 0.4, 0.1, 0.1, -0.63, bevel=0.02, seg=2)  # sash lock
    for s in (-1, 1):
        wall_box(p, "Brass", face, u + s * gw * 0.3, sill + 0.4, 0.25, 0.15, 0.08, -0.62)  # lifts
    # inside: casing, stool, apron
    ring(p, "Trim", face, u, zc, w, h, 0.4, 0.1, -EXT - 0.05, bottom=False, bevel=0.03)
    wall_box(p, "Trim", face, u, sill - 0.05, w + 1.2, 0.75, 0.14, -EXT - 0.22, bevel=0.04, seg=2)
    wall_box(p, "Trim", face, u, sill - 0.45, w + 0.8, 0.08, 0.6, -EXT - 0.05)
    if shutters:
        for s in (-1, 1):
            su = u + s * (w / 2 + 0.55 + 0.85)
            ring(p, "Shutter", face, su, zc, 1.1, h + 0.1, 0.22, 0.12, 0.16, bevel=0.02)
            wall_box(p, "Shutter", face, su, zc, 1.1, 0.1, 0.22, 0.16)
            n = int((h + 0.1) / 0.36)
            for k in range(n):
                z = zc - (h + 0.1) / 2 + (k + 0.5) * (h + 0.1) / n
                if abs(z - zc) > 0.2:
                    wall_box(p, "Shutter", face, su, z, 1.1, 0.04, 0.32, 0.16, tilt=0.55)
            wall_box(p, "Metal_Black", face, u + s * (w / 2 + 0.55 + 1.85), zc - h / 2 + 0.6, 0.12, 0.2, 0.35, 0.12)
    WINDOWS.append((face, u, sill, w, h, floor, curtains and not frosted))
    return (u - w / 2, u + w / 2, sill, sill + h)


def door_leaf(p, w, h, t, mat, style="panel6", hardware="Brass"):
    """A door slab in local space: hinge edge on x=0, leaf toward +x, faces +-y."""
    if style == "panel6":
        p.box(mat, (w, t, h), (w / 2, 0, h / 2), bevel=0.02, seg=2)
        rows = [(h * 0.74, h * 0.94), (h * 0.42, h * 0.68), (0.55, h * 0.37)]
        for z0, z1 in rows:
            for cx in (w * 0.27, w * 0.73):
                for sy in (-1, 1):
                    p.box(mat, (w * 0.34, 0.07, z1 - z0), (cx, sy * (t / 2 + 0.02), (z0 + z1) / 2), bevel=0.07, seg=2)
    elif style in ("front", "glass9"):
        split = h * (0.42 if style == "glass9" else 0.5)
        p.box(mat, (w, t, split), (w / 2, 0, split / 2), bevel=0.02, seg=2)
        top = h - 0.6
        for x0, x1 in ((0, 0.6), (w - 0.6, w)):
            p.box(mat, (x1 - x0, t, h - split), ((x0 + x1) / 2, 0, (split + h) / 2), bevel=0.02, seg=2)
        p.box(mat, (w, t, 0.6), (w / 2, 0, h - 0.3), bevel=0.02, seg=2)
        p.box(mat, (w - 1.2, t, 0.35), (w / 2, 0, split + 0.17), bevel=0.02, seg=2)
        gz0, gz1 = split + 0.35, top
        p.box("Glass", (w - 1.2, 0.05, gz1 - gz0), (w / 2, 0, (gz0 + gz1) / 2))
        nx, nz = (3, 3) if style == "glass9" else (2, 2)
        for i in range(1, nx):
            p.box(mat, (0.08, t * 0.6, gz1 - gz0), (0.6 + (w - 1.2) * i / nx, 0, (gz0 + gz1) / 2))
        for j in range(1, nz):
            p.box(mat, (w - 1.2, t * 0.6, 0.08), (w / 2, 0, gz0 + (gz1 - gz0) * j / nz))
        for cx in (w * 0.28, w * 0.72):
            for sy in (-1, 1):
                p.box(mat, (w * 0.32, 0.07, split - 1.0), (cx, sy * (t / 2 + 0.02), split / 2 + 0.1), bevel=0.07, seg=2)
        if style == "front":
            p.box("Brass", (w - 0.4, 0.04, 0.7), (w / 2, -t / 2 - 0.02, 0.4))  # kick plate
    for z in (0.9, h / 2, h - 0.9):  # hinges
        p.box(hardware, (0.14, t + 0.04, 0.45), (0.0, 0, z), bevel=0.02, seg=2)
    for sy in (-1, 1):  # lever sets
        x = w - 0.38
        p.cyl(hardware, 0.16, 0.06, (x, sy * t / 2, 3.6), seg=20, rot=(-math.pi / 2 * sy, 0, 0))
        p.tube(hardware, [(x, sy * (t / 2 + 0.04), 3.6), (x, sy * (t / 2 + 0.28), 3.6),
                          (x - 0.25, sy * (t / 2 + 0.34), 3.58), (x - 0.75, sy * (t / 2 + 0.34), 3.55)], 0.05, seg=10)
        if style == "front":
            p.cyl(hardware, 0.14, 0.12, (x, sy * t / 2, 4.3), seg=20, rot=(-math.pi / 2 * sy, 0, 0))


def hang_door(layer, name, face, u0, u1, z0, hinge_end=0, swing=1, angle=0.0, style="panel6", mat="Trim",
              wall_t=0.5, h=DOOR_H - 0.1, room=None, ext=False, pocket=0):
    """Hang a leaf in the opening u0..u1 of a wall. swing: +1/-1 = which side of the wall it opens to
    (along the face normal); angle in degrees (0 = closed)."""
    axis, plane, sign = face
    t = 0.18
    w = (u1 - u0) - 0.08
    hu = u0 + 0.04 if hinge_end == 0 else u1 - 0.04
    nrm = sign * swing
    off = (wall_t / 2 - t / 2 - 0.02) * nrm
    if pocket:  # sliding pocket door: the leaf is parked inside the wall, the opening stays clear
        hu = u0 - w if pocket < 0 else u1 + 0.02
        hinge_end, off, angle = 0, 0.0, 0.0
    centre = plane - sign * wall_t / 2 if ext else plane
    if axis == "y":
        pos = (hu, centre + off, z0)
        base = (1.0 if hinge_end == 0 else -1.0, 0.0)
        n = (0.0, nrm)
    else:
        pos = (centre + off, hu, z0)
        base = (0.0, 1.0 if hinge_end == 0 else -1.0)
        n = (nrm, 0.0)
    a0 = math.atan2(base[1], base[0])
    turn = 1 if base[0] * n[1] - base[1] * n[0] > 0 else -1
    p = Piece(name, layer, pos, a0 + turn * math.radians(angle), kind="Door", room=room)
    door_leaf(p, w, h, t, mat, style)
    p.extra = {"hinge_open_deg": angle, "open_dir": turn}
    DOORS.append({"name": p.name, "hinge": [round(c, 3) for c in pos], "closed_rot_deg": round(math.degrees(a0), 1),
                  "open_dir": turn, "angle": angle, "width": round(w, 2), "height": h, "room": room, "pocket": bool(pocket)})
    return p


def cased_opening(p, face, u0, u1, z0, h, wall_t=0.5, leaf=False):
    """Trim both sides of a partition opening and line its jambs. Returns the wall opening."""
    u, w = (u0 + u1) / 2, u1 - u0
    OPENINGS.append({"floor": 0 if z0 < F1 - 1 else 1, "axis": face[0], "plane": face[1], "u0": u0, "u1": u1})
    for s in (-1, 1):
        ring(p, "Trim", (face[0], face[1], s), u, z0 + h / 2, w, h, 0.4, 0.1, wall_t / 2 + 0.05, bottom=False,
             bevel=0.03)
    for su in (u0 + 0.05, u1 - 0.05):
        wall_box(p, "Trim", face, su, z0 + h / 2, 0.1, wall_t + 0.04, h, 0)
    wall_box(p, "Trim", face, u, z0 + h - 0.05, w, wall_t + 0.04, 0.1, 0)
    if leaf:  # door stop
        for su in (u0 + 0.13, u1 - 0.13):
            wall_box(p, "Trim", face, su, z0 + h / 2, 0.06, 0.12, h, 0.0)
    return (u0, u1, z0 - 0.15, z0 + h)


# ---------------------------------------------------------------------------------------------
# exterior
# ---------------------------------------------------------------------------------------------
def build_exterior(S):
    g, u, rf = S["Ground"], S["Upper"], S["Roof"]
    ops = {(k, f): [] for k in "FBLR" for f in (0, 1)}
    faces = {"F": FRONT, "B": BACK, "L": LEFT, "R": RIGHT}
    spec = [
        ("F", 0, -18.5, {}), ("F", 0, -9.5, {}), ("F", 0, 11.0, {}), ("F", 0, 19.0, {}),
        ("F", 1, -18.5, {}), ("F", 1, -9.5, {}), ("F", 1, 1.0, {"w": 4.0}), ("F", 1, 11.0, {}), ("F", 1, 19.0, {}),
        ("B", 0, -18.5, {}), ("B", 0, -9.5, {}),
        ("B", 0, 15.0, {"w": 7.0, "h": 4.5, "sill": F0 + 4.4, "shutters": False, "grille": (4, 1), "curtains": False}),
        ("B", 1, -18.5, {"w": 4.0, "h": 4.0, "sill": F1 + 4.2, "frosted": True, "shutters": False}),
        ("B", 1, -8.0, {"w": 3.0, "h": 4.0, "sill": F1 + 4.2, "frosted": True, "shutters": False}),
        ("B", 1, 1.0, {"w": 4.0}), ("B", 1, 11.0, {}), ("B", 1, 19.0, {}),
        ("L", 0, -13.0, {"shutters": False}), ("L", 0, -1.0, {"shutters": False}), ("L", 0, 10.0, {"shutters": False}),
        ("L", 1, -13.0, {"shutters": False}), ("L", 1, -1.0, {"shutters": False}),
        ("L", 1, 10.0, {"w": 4.0, "h": 4.0, "sill": F1 + 4.2, "frosted": True, "shutters": False}),
        ("R", 0, 12.0, {"w": 4.0, "h": 4.0, "sill": F0 + 4.4, "shutters": False, "curtains": False}),
        ("R", 1, -12.0, {"shutters": False}), ("R", 1, 8.5, {"shutters": False}),
    ]
    for key, floor, uu, kw in spec:
        p = g if floor == 0 else u
        sill = kw.pop("sill", SILL0 if floor == 0 else SILL1)
        ops[key, floor].append(window(p, faces[key], uu, sill, floor, **kw))

    # front entry: door + sidelights under an entablature
    ops["F", 0].append(front_entry(g))
    ops["B", 0].append((1 - 2.15, 1 + 2.15, F0, F0 + DOOR_H + 0.1))
    ring(g, "Trim", BACK, 1.0, F0 + (DOOR_H + 0.1) / 2, 4.3, DOOR_H + 0.1, 0.55, 0.22, 0.11, bottom=False, bevel=0.02)
    ring(g, "Trim", BACK, 1.0, F0 + (DOOR_H + 0.1) / 2, 4.3, DOOR_H + 0.1, 0.4, 0.1, -EXT - 0.05, bottom=False,
         bevel=0.03)
    for s in (-1, 1):
        wall_box(g, "Trim", BACK, 1.0 + s * 2.1, F0 + DOOR_H / 2, 0.1, EXT, DOOR_H + 0.1, -EXT / 2)
    hang_door("Ground", "DOOR_Back", BACK, 1 - 2.15, 1 + 2.15, F0, hinge_end=0, swing=-1, angle=0, style="glass9",
              mat="Trim", wall_t=EXT, room="Hall", ext=True)
    g.box("Brick", (7.0, 4.0, F0 - 0.3), (1.0, D / 2 + 2.0, (F0 - 0.3) / 2), bevel=0.03, seg=2)  # stoop
    g.box("Stone", (7.4, 4.3, 0.3), (1.0, D / 2 + 2.1, F0 - 0.15), bevel=0.05, seg=2)
    g.box("Brick", (6.0, 1.4, 0.6), (1.0, D / 2 + 4.6, 0.3), bevel=0.03, seg=2)

    spans = {"F": (FRONT, -W / 2, W / 2), "B": (BACK, -W / 2, W / 2),
             "L": (LEFT, -D / 2 + EXT, D / 2 - EXT), "R": (RIGHT, -D / 2 + EXT, D / 2 - EXT)}
    for key, (face, u0, u1) in spans.items():
        for floor, z0, z1, bz, cz in ((0, BASE, BASE + FLOOR, F0, CEIL0), (1, BASE + FLOOR, TOP, F1, CEIL1)):
            p = Piece(f"Wall_{key}{floor}", "Ground" if floor == 0 else "Upper", kind="Shell")
            for a, b, paint in room_segments(floor, face, u0, u1, -face[2], EXT + 0.6):
                wall(p, face, a, b, z0, z1, ops[key, floor], [("Siding", 0.3, -0.15, 0)], crown=False)
                wall(p, face, a, b, z0, cz, ops[key, floor], [(paint, EXT - 0.3, -0.55, -1)], base_z=bz)
                if z1 > cz:
                    wall_box(p, paint, face, (a + b) / 2, (cz + z1) / 2, b - a, EXT - 0.3, z1 - cz, -0.55)

    # foundation (brick veneer + cap), water table, belly band, corner boards, frieze
    g.box("Brick", (W + 0.6, D + 0.6, BASE), (0, 0, BASE / 2))
    for s in (-1, 1):
        g.box("Stone", (W + 0.9, 0.45, 0.2), (0, s * (D / 2 + 0.12), BASE + 0.05), bevel=0.04, seg=2)
        g.box("Stone", (0.45, D + 0.9, 0.2), (s * (W / 2 + 0.12), 0, BASE + 0.05), bevel=0.04, seg=2)
        g.box("Trim", (W + 0.5, 0.45, 0.7), (0, s * (D / 2 + 0.02), BASE + FLOOR), bevel=0.04, seg=2)
        g.box("Trim", (0.45, D - 0.5, 0.7), (s * (W / 2 + 0.02), 0, BASE + FLOOR), bevel=0.04, seg=2)
        u.box("Trim", (W + 0.4, 0.35, 1.0), (0, s * (D / 2 + 0.02), TOP - 0.5), bevel=0.03, seg=2)
        u.box("Trim", (0.35, D - 0.4, 1.0), (s * (W / 2 + 0.02), 0, TOP - 0.5), bevel=0.03, seg=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            if sx > 0 and sy < 0:
                continue  # behind the garage
            g.box("Trim", (0.8, 0.8, FLOOR - 0.35), (sx * (W / 2 - 0.25), sy * (D / 2 - 0.25), BASE + (FLOOR - 0.35) / 2),
                  bevel=0.04, seg=2)
            u.box("Trim", (0.8, 0.8, FLOOR - 0.35), (sx * (W / 2 - 0.25), sy * (D / 2 - 0.25),
                                                     BASE + FLOOR + (FLOOR + 0.35) / 2), bevel=0.04, seg=2)
    build_roof(rf)
    build_garage(S["Garage"])
    build_porch(g)


def front_entry(g):
    u, w, h = 1.0, 7.8, DOOR_H + 0.3
    z0 = F0
    zc = z0 + h / 2
    for s in (-1, 1):  # pilasters + entablature
        wall_box(g, "Trim", FRONT, u + s * (w / 2 + 0.4), zc, 0.8, 0.35, h, 0.17, bevel=0.03, seg=2)
        wall_box(g, "Trim", FRONT, u + s * (w / 2 + 0.4), z0 + 0.3, 1.0, 0.5, 0.6, 0.25, bevel=0.03, seg=2)
        wall_box(g, "Trim", FRONT, u + s * (w / 2 + 0.4), z0 + h - 0.2, 1.0, 0.5, 0.4, 0.25, bevel=0.03, seg=2)
    wall_box(g, "Trim", FRONT, u, z0 + h + 0.55, w + 2.2, 0.45, 1.1, 0.22, bevel=0.03, seg=2)
    wall_box(g, "Trim", FRONT, u, z0 + h + 1.2, w + 2.8, 0.8, 0.25, 0.38, bevel=0.05, seg=2)
    wall_box(g, "Trim", FRONT, u, z0 + h + 1.42, w + 3.0, 0.95, 0.2, 0.45, bevel=0.05, seg=2)
    for s in (-1, 1):  # jambs, mullions, sidelights
        wall_box(g, "Trim", FRONT, u + s * (w / 2 - 0.05), zc, 0.1, EXT, h, -EXT / 2)
        wall_box(g, "Trim", FRONT, u + s * 2.15, zc, 0.3, EXT * 0.8, h, -EXT / 2)
        su = u + s * 3.05
        wall_box(g, "Trim", FRONT, su, z0 + 1.3, 1.5, 0.3, 2.6, -0.3, bevel=0.02, seg=2)
        wall_box(g, "Trim", FRONT, su, z0 + 1.3, 1.0, 0.36, 2.0, -0.3, bevel=0.06, seg=2)
        ring(g, "Trim", FRONT, su, z0 + 2.6 + (h - 2.75) / 2, 1.2, h - 2.95, 0.15, 0.25, -0.3)
        wall_box(g, "Glass", FRONT, su, z0 + 2.6 + (h - 2.75) / 2, 1.2, 0.04, h - 2.95, -0.3)
        for j in (1, 2):
            wall_box(g, "Trim", FRONT, su, z0 + 2.75 + (h - 2.95) * j / 3, 1.2, 0.1, 0.07, -0.3)
    wall_box(g, "Trim", FRONT, u, z0 + h - 0.05, w, EXT, 0.1, -EXT / 2)
    wall_box(g, "Stone", FRONT, u, z0 - 0.05, w + 0.6, EXT + 0.6, 0.12, 0.0, bevel=0.03, seg=2)  # threshold
    ring(g, "Trim", FRONT, u, zc, w, h, 0.4, 0.1, -EXT - 0.05, bottom=False, bevel=0.03)
    hang_door("Ground", "DOOR_Front", FRONT, u - 2.0, u + 2.0, z0, hinge_end=0, swing=-1, angle=0, style="front",
              mat="Door_Front", wall_t=EXT, h=DOOR_H, room="Hall", ext=True)
    for s in (-1, 1):
        fixtures.lantern("Ground", fpt(FRONT, u + s * (w / 2 + 1.6), z0 + 6.2, 0.0), FRONT, "Porch")
    return (u - w / 2, u + w / 2, z0 - 0.1, z0 + h)


def _gable_roof(p, x0, x1, y0, y1, z, rise, over, along="x", shingle="Shingle_X", ends=(True, True), gutters=True,
                eaves=(True, True)):
    """A gable roof over the rectangle, ridge along `along`. Slabs, fascia, soffits, rakes, ridge
    cap, gutters. Returns nothing; everything goes into piece p."""
    th = 0.7
    if along == "x":
        a0, a1, b0, b1 = x0, x1, y0, y1
    else:
        a0, a1, b0, b1 = y0, y1, x0, x1
    half = (b1 - b0) / 2
    bc = (b0 + b1) / 2
    slope = rise / half
    eave = z - over * slope
    ext0 = over if ends[0] else 0.0
    ext1 = over if ends[1] else 0.0

    def P(a, b, zz):
        return (a, b, zz) if along == "x" else (b, a, zz)

    def prism(mat, prof, aa0, aa1):
        p.prism(mat, prof, along, aa0, aa1)

    # gable-end walls (siding triangles) filled solid
    prism("Siding", [(b0, z), (b1, z), (bc, z + rise)], a0, a1)
    for s in (-1, 1):
        if not eaves[(s + 1) // 2]:
            prof = [(bc + s * half, z), (bc, z + rise), (bc, z + rise + th), (bc + s * half, z + th)]
            prism(shingle, prof if s > 0 else list(reversed(prof)), a0 - ext0, a1 + ext1)
            continue
        be = bc + s * (half + over)
        prof = [(be, eave), (bc, z + rise), (bc, z + rise + th), (be, eave + th)]
        prism(shingle, prof if s > 0 else list(reversed(prof)), a0 - ext0, a1 + ext1)
        # fascia + soffit + frieze
        fb = P((a0 + a1) / 2 + (ext1 - ext0) / 2, be, eave + 0.15)
        size = (a1 - a0 + ext0 + ext1, 0.25, 1.1) if along == "x" else (0.25, a1 - a0 + ext0 + ext1, 1.1)
        p.box("Trim", size, fb, bevel=0.03, seg=2)
        sb = P((a0 + a1) / 2 + (ext1 - ext0) / 2, bc + s * (half + over / 2), eave - 0.35)
        ssize = (a1 - a0 + ext0 + ext1, over, 0.15) if along == "x" else (over, a1 - a0 + ext0 + ext1, 0.15)
        p.box("Trim", ssize, sb)
        if gutters:
            gb = P((a0 + a1) / 2 + (ext1 - ext0) / 2, be + s * 0.35, eave - 0.05)
            gsize = (a1 - a0 + ext0 + ext1, 0.55, 0.55) if along == "x" else (0.55, a1 - a0 + ext0 + ext1, 0.55)
            p.box("Gutter", gsize, gb, bevel=0.12, seg=3)
    ridge = P((a0 + a1) / 2 + (ext1 - ext0) / 2, bc, z + rise + th + 0.05)
    rsize = (a1 - a0 + ext0 + ext1, 1.1, 0.35) if along == "x" else (1.1, a1 - a0 + ext0 + ext1, 0.35)
    p.box(shingle, rsize, ridge, bevel=0.15, seg=3)
    for end, aa, on in ((-1, a0 - ext0, ends[0]), (1, a1 + ext1, ends[1])):
        if not on:
            continue
        for s in (-1, 1):
            be = bc + s * (half + over) if eaves[(s + 1) // 2] else bc + s * half
            ez = eave if eaves[(s + 1) // 2] else z
            prof = [(be, ez - 0.45), (bc, z + rise - 0.45), (bc, z + rise + th + 0.05), (be, ez + th + 0.05)]
            prism("Trim", prof if s > 0 else list(reversed(prof)), aa - 0.15 + end * 0.1, aa + 0.15 + end * 0.1)
    return eave


def build_roof(rf):
    rf.box("Paint_White", (2 * IN_X, 2 * IN_Y, 0.4), (0, 0, TOP - 0.2))  # ceiling of the upper floor
    eave = _gable_roof(rf, -W / 2, W / 2, -D / 2, D / 2, TOP, RISE, OVER, "x", "Shingle_X")
    # gable vents
    for sx in (-1, 1):
        x = sx * (W / 2 + 0.1)
        rf.box("Trim", (0.3, 3.2, 2.2), (x, 0, TOP + RISE * 0.45), bevel=0.04, seg=2)
        for k in range(5):
            rf.box("Shutter", (0.35, 2.6, 0.12), (x + sx * 0.05, 0, TOP + RISE * 0.45 - 0.8 + k * 0.4), rot=(0.5, 0, 0))
    # downspouts at the four corners (front-right corner drains onto the garage roof)
    for sx, sy in ((-1, -1), (-1, 1), (1, 1)):
        x, y = sx * (W / 2 + 0.3), sy * (D / 2 + OVER + 0.35)
        yw = sy * (D / 2 + 0.3)
        rf.tube("Gutter", [(x, y, eave - 0.2), (x, (y + yw) / 2, eave - 1.0), (x, yw, eave - 1.8), (x, yw, 0.8),
                           (x, yw + sy * 0.6, 0.2)], 0.22, seg=10)
    # chimney: brick stack outside the left gable, stone cap, two clay flues
    cx = -W / 2 - 2.0
    h = TOP + RISE + 3.5
    rf.box("Brick", (3.6, 6.0, h), (cx, CHIMNEY_Y, h / 2))
    rf.box("Brick", (4.4, 6.8, 2.0), (cx, CHIMNEY_Y, 1.0))
    rf.box("Stone", (4.3, 6.7, 0.5), (cx, CHIMNEY_Y, h + 0.25), bevel=0.06, seg=2)
    for dy in (-1.2, 1.2):
        rf.lathe("Pot_Terracotta", [(0.5, 0), (0.45, 1.2), (0.55, 1.3), (0.55, 1.4), (0.4, 1.4), (0.4, 0.2)],
                 (cx, CHIMNEY_Y + dy, h + 0.5), seg=16)
    rf.box("Metal_Black", (0.15, 4.0, 0.05), (cx + 1.8, CHIMNEY_Y, TOP + 1.2))  # flashing line


def build_garage(p):
    gw, gd = GX1 - GX0, GY1 - GY0
    gcx, gcy = (GX0 + GX1) / 2, (GY0 + GY1) / 2
    p.box("Concrete_Plain", (gw + 0.4, gd + 0.4, 0.4), (gcx, gcy, 0.2))
    p.box("Brick", (gw + 0.5, gd + 0.5, 1.0), (gcx, gcy, 0.5))
    p.box("Siding", (gw, gd, GTOP - 1.0), (gcx, gcy, (GTOP + 1.0) / 2))
    for x, y in ((GX1 - 0.25, GY0 + 0.25), (GX1 - 0.25, GY1 - 0.25)):
        p.box("Trim", (0.8, 0.8, GTOP - 1.0), (x, y, (GTOP + 1.0) / 2), bevel=0.04, seg=2)
    for s in (-1, 1):
        p.box("Trim", (gw + 0.3, 0.35, 0.9), (gcx, GY0 + (gd if s > 0 else 0) + s * 0.02, GTOP - 0.45),
              bevel=0.03, seg=2)
    _gable_roof(p, GX0, GX1, GY0, GY1, GTOP, GRISE, OVER, "y", "Shingle_Y", ends=(True, True), eaves=(False, True))
    gface = ("y", GY0, -1)
    p.box("Trim", (0.35, gd, 0.9), (GX1 + 0.02, gcy, GTOP - 0.45), bevel=0.03, seg=2)
    # 16 x 8.5 sectional door: 4 sections x 8 raised panels, glazed top row
    dw, dh = 16.0, 8.5
    wall_box(p, "Trim", gface, gcx, 1.0 + dh / 2, dw, 0.3, dh, 0.05)
    ring(p, "Trim", gface, gcx, 1.0 + dh / 2, dw, dh, 0.7, 0.3, 0.15, bottom=False, bevel=0.03)
    for row in range(4):
        z = 1.0 + dh * (row + 0.5) / 4
        wall_box(p, "Trim", gface, gcx, 1.0 + dh * row / 4, dw, 0.35, 0.06, 0.12)
        for col in range(8):
            uu = gcx - dw / 2 + dw * (col + 0.5) / 8
            if row == 3:
                wall_box(p, "Glass", gface, uu, z, dw / 8 - 0.5, 0.05, dh / 4 - 0.6, 0.18)
                ring(p, "Trim", gface, uu, z, dw / 8 - 0.5, dh / 4 - 0.6, 0.08, 0.1, 0.22)
            else:
                wall_box(p, "Trim", gface, uu, z, dw / 8 - 0.45, 0.12, dh / 4 - 0.55, 0.22, bevel=0.08, seg=2)
    wall_box(p, "Metal_Black", gface, gcx, 2.2, 1.2, 0.2, 0.15, 0.3)
    p.box("Trim", (dw + 1.4, 0.6, 0.6), (gcx, GY0 - 0.3, 1.0 + dh + 1.0), bevel=0.04, seg=2)
    for s in (-1, 1):
        fixtures.lantern("Garage", fpt(gface, gcx + s * (dw / 2 + 1.6), 7.5, 0.0), gface, "Garage")
    # side door + window
    sface = ("x", GX1, 1)
    ring(p, "Trim", sface, GY0 + 16.0, 1.0 + 4.0, 3.8, 8.0, 0.5, 0.25, 0.12, bottom=False, bevel=0.02)
    wall_box(p, "Trim", sface, GY0 + 16.0, 5.0, 3.8, 0.2, 8.0, 0.06)
    wall_box(p, "Glass", sface, GY0 + 16.0, 6.5, 2.6, 0.2, 3.0, 0.08)
    wall_box(p, "Brass", sface, GY0 + 16.0 - 1.4, 4.6, 0.15, 0.4, 0.3, 0.2)
    ring(p, "Trim", sface, GY0 + 7.0, 6.0, 3.5, 3.5, 0.4, 0.25, 0.12, bevel=0.02)
    wall_box(p, "Glass", sface, GY0 + 7.0, 6.0, 3.5, 0.05, 3.5, 0.05)
    wall_box(p, "Trim", sface, GY0 + 7.0, 4.1, 4.6, 0.7, 0.2, 0.3, bevel=0.03, seg=2)


def build_porch(g):
    x0, x1 = -6.0, 8.0
    depth = 7.0
    yw = -D / 2
    yf = yw - depth
    cx = (x0 + x1) / 2
    g.box("Brick", (x1 - x0, depth, F0 - 0.25), (cx, yw - depth / 2, (F0 - 0.25) / 2))
    g.box("Wood_Deck", (x1 - x0 + 0.3, depth + 0.1, 0.25), (cx, yw - depth / 2 - 0.05, F0 - 0.125), bevel=0.04, seg=2)
    for k, hh in enumerate((F0 - 0.45, (F0 - 0.45) / 2)):  # two steps
        g.box("Brick", (6.2, 1.3, hh), (1.0, yf - 0.65 - k * 1.3, hh / 2))
        g.box("Stone", (6.5, 1.45, 0.18), (1.0, yf - 0.65 - k * 1.3, hh + 0.09), bevel=0.05, seg=2)
    lo, hi = F0 + 9.6, F0 + 11.7
    for x in (x0 + 0.6, x1 - 0.6):  # tapered square columns
        yc = yf + 0.7
        g.box("Trim", (1.4, 1.4, 0.7), (x, yc, F0 + 0.35), bevel=0.05, seg=2)
        g.box("Trim", (1.0, 1.0, lo - F0 - 1.3), (x, yc, F0 + 0.7 + (lo - F0 - 1.3) / 2), taper=0.82, bevel=0.03, seg=2)
        g.box("Trim", (1.3, 1.3, 0.3), (x, yc, lo - 0.45), bevel=0.05, seg=2)
        g.box("Trim", (1.5, 1.5, 0.3), (x, yc, lo - 0.15), bevel=0.05, seg=2)
    g.box("Trim", (x1 - x0 + 0.2, 1.0, 1.0), (cx, yf + 0.7, lo + 0.5), bevel=0.04, seg=2)  # beam
    for xa, xb in ((x0 + 1.3, 1 - 3.1), (1 + 3.1, x1 - 1.3)):  # railings
        xm, ln = (xa + xb) / 2, xb - xa
        g.box("Trim", (ln, 0.45, 0.2), (xm, yf + 0.7, F0 + 3.2), bevel=0.06, seg=2)
        g.box("Trim", (ln, 0.3, 0.25), (xm, yf + 0.7, F0 + 0.4))
        n = max(2, int(ln / 0.55))
        for i in range(1, n):
            g.box("Trim", (0.2, 0.2, 2.6), (xa + ln * i / n, yf + 0.7, F0 + 1.8))
    for x in (x0 + 0.6, x1 - 0.6):
        ln = depth - 1.5
        g.box("Trim", (0.45, ln, 0.2), (x, yw - ln / 2, F0 + 3.2), bevel=0.06, seg=2)
        for i in range(1, 11):
            g.box("Trim", (0.2, 0.2, 2.6), (x, yw - ln * i / 11, F0 + 1.8))
    # shed roof, beadboard ceiling, fascia, gutter
    ov = 0.9
    prof = [(yf - ov, lo + 0.9), (yw, hi), (yw, hi + 0.6), (yf - ov, lo + 1.5)]
    g.prism("Shingle_X", list(reversed(prof)), "x", x0 - ov, x1 + ov)
    g.box("Paint_White", (x1 - x0, depth, 0.15), (cx, yw - depth / 2, lo + 0.95))
    for k in range(int(depth / 0.35)):
        g.box("Trim", (x1 - x0, 0.04, 0.04), (cx, yw - 0.2 - k * 0.35, lo + 0.86))
    g.box("Trim", (x1 - x0 + 2 * ov, 0.25, 0.9), (cx, yf - ov, lo + 1.1), bevel=0.03, seg=2)
    g.box("Gutter", (x1 - x0 + 2 * ov, 0.5, 0.5), (cx, yf - ov - 0.35, lo + 0.95), bevel=0.1, seg=3)
    fixtures.flush_light("Ground", (cx, yw - depth / 2, lo + 0.88), "Porch", small=True)


# ---------------------------------------------------------------------------------------------
# interior shell
# ---------------------------------------------------------------------------------------------
HOLE = (STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1)


def _minus_hole(r, hole):
    x0, x1, y0, y1 = r
    hx0, hx1, hy0, hy1 = hole
    if hx1 <= x0 or hx0 >= x1 or hy1 <= y0 or hy0 >= y1:
        return [r]
    out = []
    if hx0 > x0:
        out.append((x0, hx0, y0, y1))
    if hx1 < x1:
        out.append((hx1, x1, y0, y1))
    if hy0 > y0:
        out.append((max(x0, hx0), min(x1, hx1), y0, hy0))
    if hy1 < y1:
        out.append((max(x0, hx0), min(x1, hx1), hy1, y1))
    return out


def _partition(p, floor, face, u0, u1, z0, z1, openings, base_z):
    """A 0.5 partition painted per side according to the rooms it divides."""
    axis, plane, _ = face
    p = Piece("Partition", p.layer, kind="Shell")
    plus = room_segments(floor, (axis, plane, 1), u0, u1, 1, 0.5)
    minus = room_segments(floor, (axis, plane, 1), u0, u1, -1, 0.5)
    for segs, side in ((plus, 1), (minus, -1)):
        for a, b, paint in segs:
            wall(p, (axis, plane, 1), a, b, z0, z1, openings, [(paint, 0.25, side * 0.125, side)], base_z=base_z)


def build_interior(S):
    g, u = S["Ground"], S["Upper"]
    for floor, z, hole in ((0, BASE, None), (1, BASE + FLOOR, HOLE)):
        p = Piece("Floors", "Ground" if floor == 0 else "Upper", kind="Shell")
        for name, (rect, finish, _) in ROOMS[floor].items():
            parts = _minus_hole(rect, hole) if hole else [rect]
            for x0, x1, y0, y1 in parts:
                p.box(finish, (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.05))
    for x0, x1, y0, y1 in _minus_hole((-IN_X, IN_X, -IN_Y, IN_Y), HOLE):
        u.box("Paint_White", (x1 - x0, y1 - y0, 0.6), ((x0 + x1) / 2, (y0 + y1) / 2, CEIL0 + 0.3))
    # stairwell lining (the slab edge)
    u.box("Trim", (STAIR_X1 - STAIR_X0, 0.15, 0.6), ((STAIR_X0 + STAIR_X1) / 2, STAIR_Y0 - 0.07, CEIL0 + 0.3))
    u.box("Trim", (0.15, STAIR_Y1 - STAIR_Y0, 0.6), (STAIR_X0 - 0.07, (STAIR_Y0 + STAIR_Y1) / 2, CEIL0 + 0.3))

    H = DOOR_H
    # ground floor partitions + doors
    fx4, fx6 = ("x", -4, 1), ("x", 6, 1)
    _partition(g, 0, fx4, -IN_Y, IN_Y, BASE, CEIL0,
               [cased_opening(g, fx4, -13.0, -4.0, F0, 8.8), cased_opening(g, fx4, 6.0, 12.0, F0, 8.8)], F0)
    _partition(g, 0, fx6, -IN_Y, IN_Y, BASE, CEIL0,
               [cased_opening(g, fx6, -14.6, -10.6, F0, H, leaf=True), cased_opening(g, fx6, 11.2, 15.8, F0, 8.8)], F0)
    hang_door("Ground", "DOOR_Office", fx6, -14.6, -10.6, F0, hinge_end=0, swing=1, angle=90, room="Office")
    fy3, fym1 = ("y", 3, 1), ("y", -1, 1)
    _partition(g, 0, fy3, -IN_X, -4.25, BASE, CEIL0, [cased_opening(g, fy3, -19.0, -9.0, F0, 8.8)], F0)
    _partition(g, 0, fym1, 6.25, IN_X, BASE, CEIL0, [cased_opening(g, fym1, 12.8, 16.8, F0, H, leaf=True)], F0)
    hang_door("Ground", "DOOR_OfficeKitchen", fym1, 12.8, 16.8, F0, hinge_end=0, swing=1, angle=90, room="Kitchen")
    # upper floor partitions + doors
    z0 = BASE + FLOOR
    _partition(u, 1, fx4, -IN_Y, IN_Y, z0, CEIL1,
               [cased_opening(u, fx4, -6.4, -2.4, F1, H, leaf=True), cased_opening(u, fx4, 8.4, 12.4, F1, H, leaf=True)],
               F1)
    hang_door("Upper", "DOOR_Master", fx4, -6.4, -2.4, F1, hinge_end=1, swing=-1, angle=90, room="Master")
    hang_door("Upper", "DOOR_HallBath", fx4, 8.4, 12.4, F1, room="HallBath", pocket=-1)
    _partition(u, 1, fx6, -IN_Y, IN_Y, z0, CEIL1,
               [cased_opening(u, fx6, -14.6, -10.6, F1, H, leaf=True), cased_opening(u, fx6, 11.0, 15.0, F1, H, leaf=True)],
               F1)
    hang_door("Upper", "DOOR_KidsRoom", fx6, -14.6, -10.6, F1, hinge_end=0, swing=1, angle=90, room="KidsRoom")
    hang_door("Upper", "DOOR_GuestRoom", fx6, 11.0, 15.0, F1, hinge_end=0, swing=1, angle=90, room="GuestRoom")
    fy4 = ("y", 4, 1)
    _partition(u, 1, fy4, -IN_X, -4.25, z0, CEIL1, [cased_opening(u, fy4, -22.6, -18.6, F1, H, leaf=True)], F1)
    hang_door("Upper", "DOOR_MasterBath", fy4, -22.6, -18.6, F1, room="MasterBath", pocket=1)
    _partition(u, 1, ("x", -12, 1), 4.25, IN_Y, z0, CEIL1, [], F1)
    _partition(u, 1, fym1, 6.25, IN_X, z0, CEIL1, [], F1)
    build_stairs(g, u)


def _baluster(p, x, y, z, h):
    p.lathe("Trim", [(0.16, 0), (0.16, 0.5), (0.1, 0.6), (0.07, 1.0), (0.09, h * 0.55), (0.06, h * 0.75),
                     (0.08, h - 0.35), (0.12, h - 0.3), (0.12, h)], (x, y, z), seg=10)


def _newel(p, x, y, z, h=4.2):
    p.box("Trim", (0.75, 0.75, h - 0.5), (x, y, z + (h - 0.5) / 2), bevel=0.05, seg=2)
    for k in range(2):
        p.box("Trim", (0.6, 0.6, 0.05), (x, y, z + 1.0 + k * 1.6))
    p.box("Wood_Stair", (0.95, 0.95, 0.25), (x, y, z + h - 0.38), bevel=0.06, seg=2)
    p.sphere("Wood_Stair", 0.3, (x, y, z + h - 0.05), seg=14, rings=8)


def build_stairs(g, u):
    g = Piece("Stairs", "Ground", kind="Shell")
    u = Piece("Balustrade", "Upper", kind="Shell")
    xc, xw = (STAIR_X0 + STAIR_X1) / 2, STAIR_X1 - STAIR_X0
    rise, run = STAIR_RISE, STAIR_RUN
    for i in range(STAIR_N):
        y = STAIR_Y0 + i * run
        top = BASE + (i + 1) * rise
        g.box("Paint_Greige", (xw, run, top - BASE - 0.2), (xc, y + run / 2, (BASE + top - 0.2) / 2))
        g.box("Trim", (xw, 0.06, rise - 0.15), (xc, y + 0.03, top - rise / 2 - 0.08))  # riser
        g.box("Wood_Stair", (xw + 0.15, run + 0.12, 0.18), (xc, y + run / 2 - 0.06, top - 0.09), bevel=0.05, seg=3)
        for k in (0.25, 0.75):
            _baluster(g, STAIR_X0 + 0.25, y + run * k, top, 3.1)
    # open-side skirt board following the stair
    y0, y1 = STAIR_Y0, STAIR_Y1
    g.prism("Trim", [(y0, BASE), (y0, BASE + rise + 0.3), (y1, BASE + FLOOR + 0.3), (y1, BASE + FLOOR - 1.2)], "x",
            STAIR_X0 - 0.12, STAIR_X0 + 0.02)
    # handrail along the slope + newel posts
    hz = 3.1 + 0.15
    g.tube("Wood_Stair", [(STAIR_X0 + 0.25, y0 + 0.3, BASE + rise + hz + 0.2),
                          (STAIR_X0 + 0.25, y1 - 0.2, BASE + FLOOR + hz - 0.05)], 0.17, seg=12)
    _newel(g, STAIR_X0 + 0.25, y0 - 0.15, F0, 4.6)
    g.tube("Wood_Stair", [(STAIR_X1 - 0.1, y0 + 0.6, BASE + rise + 2.9), (STAIR_X1 - 0.1, y1 - 0.4, BASE + FLOOR + 2.6)],
           0.1, seg=10)  # wall rail
    for yy in (y0 + 3.0, y1 - 3.0):
        g.box("Brass", (0.1, 0.15, 0.4), (STAIR_X1 - 0.03, yy, BASE + rise * ((yy - y0) / run + 1) + 2.75))
    # landing balustrade around the stairwell
    z = F1
    for pts in ([(STAIR_X0 + 0.25, y0 + 0.2, z + 3.3), (STAIR_X0 + 0.25, y1, z + 3.3)],
                [(STAIR_X0 + 0.25, y0 + 0.2, z + 3.3), (STAIR_X1, y0 + 0.2, z + 3.3)]):
        u.tube("Wood_Stair", pts, 0.17, seg=12)
    n = int((y1 - y0) / 0.55)
    for i in range(1, n):
        _baluster(u, STAIR_X0 + 0.25, y0 + 0.2 + (y1 - y0 - 0.2) * i / n, z, 3.15)
    for i in range(1, 6):
        _baluster(u, STAIR_X0 + 0.25 + (STAIR_X1 - STAIR_X0 - 0.25) * i / 6, y0 + 0.2, z, 3.15)
    _newel(u, STAIR_X0 + 0.25, y0 + 0.2, z, 4.2)
    u.box("Trim", (xw + 0.3, 0.12, 0.6), (xc, y0 - 0.06, F1 - 0.35))  # nosing / fascia at the landing edge
    u.box("Trim", (0.12, y1 - y0, 0.6), (STAIR_X0 - 0.06, (y0 + y1) / 2, F1 - 0.35))


def build_shell():
    S = {name: Piece(f"HOUSE_{name}_Shell", name, kind="Shell") for name in ("Ground", "Upper", "Roof", "Garage")}
    build_exterior(S)
    build_interior(S)
    return S


_ = (CEIL1, paint_at)
