"""
Walkability check: can a person actually walk through the house and reach everything?

Per floor, everything a person would bump into (faces of walls, furniture, open door leaves,
the stairwell) between ankle and head height is rasterised onto a 0.25-stud grid, grown by the
walker's radius, and flood-filled from the front door (ground) or the top of the stairs (upper).

It then reports:
  * doorways / the stair foot / the landing that cannot be reached,
  * furniture whose "use spot" (in front of a sofa, both sides of a bed, behind each dining
    chair, in front of the fridge, the toilet, the vanity...) cannot be reached,
  * furniture standing inside a door's swing or blocking a doorway,
and writes a plan image per floor (Docs/house/walkability_<floor>.png):
  dark = blocked, green = walkable, red dots = unreachable spots, yellow = door swings.
"""

import math
import re

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import shell
from .core import BASE, D, F0, F1, FLOOR, STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1, W

CELL = 0.25
RADIUS = 1.25  # walker half-width + margin: paths need 2.5+ studs of clear floor (a Roblox avatar is ~2 wide)
X0, Y0 = -W / 2 - 1, -D / 2 - 1
NX, NY = int((W + 2) / CELL), int((D + 2) / CELL)

# where a person stands to use a piece: name prefix -> local sides (furniture faces -Y)
USE = {
    "Sofa": ["-y"], "Loveseat": ["-y"], "Armchair": ["-y"], "ReadingChair": ["-y"], 
    "Bed": ["-x", "+x"], "Nightstand": ["-y"], "Dresser": ["-y"], "Wardrobe": ["-y"], "Bookshelf": ["-y"],
    "Buffet": ["-y"], "Fridge": ["-y"], "Range": ["-y"], "Cabinets": ["-y"], "SinkCabinet": ["-y"],
    "Dishwasher": ["-y"], "Vanity": ["-y"], "Toilet": ["-y"], "Tub": ["-y"], "Console": ["-y"],
    "Island": ["-y", "+y"], "FileCabinet": ["-y"], "Chair": ["+y"], "OfficeChair": ["+y"], "Stool": ["-y"],
    "ToyBox": ["-y"], "Bench": ["-y"], "SofaTable": ["-y", "+y"], "Buffet_": ["-y"],
}
IGNORE = ("Rug", "Runner", "DoorMat", "BathMat", "SinkRug", "Floors", "Art", "Mirror", "Clock", "CurtainRod",
          "Backsplash", "LIGHT_Can", "LIGHT_Flush", "LIGHT_Fan", "LIGHT_Pendant", "LIGHT_Chandelier",
          "LIGHT_Strip", "LIGHT_Vanity", "LIGHT_Lantern", "Uppers", "Hood", "TV", "CoatHooks", "TP", "TowelBar",
          "Window", "Bed_Throw")


def _cells(x0, x1, y0, y1):
    i0, i1 = int((x0 - X0) / CELL), int(math.ceil((x1 - X0) / CELL))
    j0, j1 = int((y0 - Y0) / CELL), int(math.ceil((y1 - Y0) / CELL))
    return max(i0, 0), min(i1, NX), max(j0, 0), min(j1, NY)


def _idx(x, y):
    return int((x - X0) / CELL), int((y - Y0) / CELL)


def rasterise(objs, floor):
    """Two grids: structure (walls, doors, windows, stairs) and furniture."""
    fz = F0 if floor == 0 else F1
    lo, hi = fz + 0.35, fz + 5.5
    walls = np.zeros((NX, NY), bool)
    furn = np.zeros((NX, NY), bool)
    names = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        if ob.type != "MESH" or ob.hide_render or ob.name.startswith(IGNORE):
            continue
        mw = ob.matrix_world
        bb = [mw @ Vector(c) for c in ob.bound_box]
        if max(v.z for v in bb) < lo or min(v.z for v in bb) > hi:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.array([mw @ v.co for v in me.vertices])
        structural = ob.get("kind") in ("Shell", "Door", "Window")
        grid = walls if structural else furn
        for poly in me.polygons:
            pts = co[list(poly.vertices)]
            zmin, zmax = pts[:, 2].min(), pts[:, 2].max()
            if zmax < lo or zmin > hi:
                continue
            i0, i1, j0, j1 = _cells(pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max())
            if i1 > i0 and j1 > j0:
                grid[i0:i1, j0:j1] = True
                if not structural:
                    for i in range(i0, i1, 2):
                        for j in range(j0, j1, 2):
                            names[(i, j)] = ob.name
        ev.to_mesh_clear()
    if floor == 1:  # the stairwell is a hole in the floor
        i0, i1, j0, j1 = _cells(STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1)
        walls[i0:i1, j0:j1] = True
    else:  # outside the walls is not part of the walk (porch/yard aside)
        pass
    return walls, furn, names


def dilate(grid, r):
    k = int(math.ceil(r / CELL))
    out = grid.copy()
    for dx in range(-k, k + 1):
        for dy in range(-k, k + 1):
            if dx * dx + dy * dy <= k * k:
                out |= np.roll(np.roll(grid, dx, 0), dy, 1)
    return out


def flood(blocked, start):
    seen = np.zeros_like(blocked)
    i, j = start
    if blocked[i, j]:
        return seen
    stack = [(i, j)]
    seen[i, j] = True
    while stack:
        i, j = stack.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < NX and 0 <= b < NY and not seen[a, b] and not blocked[a, b]:
                seen[a, b] = True
                stack.append((a, b))
    return seen


def _near_ok(seen, x, y, tol=0.5):
    """Reachable within tol of (x, y) (the exact spot may sit inside the grown margin)."""
    i, j = _idx(x, y)
    k = int(tol / CELL)
    return bool(seen[max(i - k, 0):i + k + 1, max(j - k, 0):j + k + 1].any())


SEATS = {"Sofa", "Loveseat", "Armchair", "ReadingChair", "Bench", "Stool", "Toilet"}


def targets(objs, floor):
    """[(label, [points], tolerance)] - a target is met when ANY of its points is reachable."""
    out = []
    fz = F0 if floor == 0 else F1
    for o in shell.OPENINGS:
        if o["floor"] != floor:
            continue
        u = (o["u0"] + o["u1"]) / 2
        for s in (-1, 1):
            p = (u, o["plane"] + s * 1.6) if o["axis"] == "y" else (o["plane"] + s * 1.6, u)
            out.append((f"doorway {o['axis']}={o['plane']} @{u:.1f} side {s:+d}", [p], 0.5))
    if floor == 0:
        out += [("stair foot", [((STAIR_X0 + STAIR_X1) / 2, STAIR_Y0 - 1.6)], 0.5),
                ("back door", [(1.0, D / 2 - 2.2)], 0.5)]
    else:
        out += [("stair top", [((STAIR_X0 + STAIR_X1) / 2, STAIR_Y1 + 1.6)], 0.5)]
    for ob in objs:
        base = re.sub(r"_\d+$", "", ob.name)
        sides = USE.get(base)
        if not sides or ob.type != "MESH" or abs(ob.location.z - fz) > 1.0:
            continue
        xs = [c[0] for c in ob.bound_box]
        ys = [c[1] for c in ob.bound_box]
        rot = Matrix.Rotation(ob.matrix_world.to_euler().z, 3, "Z")
        pts = []
        if base in SEATS or base == "Chair":
            for fx_ in (min(xs), max(xs)):
                w = ob.location + rot @ Vector((fx_, (min(ys) - 1.2) if sides[0] == "-y" else (max(ys) + 1.2), 0))
                pts.append((w.x, w.y))
        for sd in sides:
            loc = {"-y": ((min(xs) + max(xs)) / 2, min(ys) - 1.2), "+y": ((min(xs) + max(xs)) / 2, max(ys) + 1.2),
                   "-x": (min(xs) - 1.2, (min(ys) + max(ys)) / 2), "+x": (max(xs) + 1.2, (min(ys) + max(ys)) / 2)}[sd]
            w = ob.location + rot @ Vector((*loc, 0))
            pts.append((w.x, w.y))
        tol = 1.6 if base in SEATS or base == "Cabinets" else (1.3 if base in ("Chair", "Nightstand") else 0.6)
        out.append((f"{ob.name} ({'/'.join(sides)})", pts, tol))
    return out


def door_swings(floor, furn, names):
    problems = []
    zone = np.zeros((NX, NY), bool)
    for d in shell.DOORS:
        hz = d["hinge"][2]
        if (hz < BASE + FLOOR) != (floor == 0) or d["angle"] <= 0:
            continue
        hx, hy = d["hinge"][0], d["hinge"][1]
        a0 = math.radians(d["closed_rot_deg"])
        hits = set()
        for k in range(0, 13):
            a = a0 + d["open_dir"] * math.radians(d["angle"]) * k / 12
            for r in np.arange(0.4, d["width"] + 0.01, CELL):
                i, j = _idx(hx + r * math.cos(a), hy + r * math.sin(a))
                if 0 <= i < NX and 0 <= j < NY:
                    zone[i, j] = True
                    if furn[i, j]:
                        hits.add(names.get((i - i % 2, j - j % 2), "furniture"))
        if hits:
            problems.append(f"{d['name']} swings into: {', '.join(sorted(hits))}")
    for o in shell.OPENINGS:
        if o["floor"] != floor:
            continue
        for s in (-1, 1):
            if o["axis"] == "y":
                i0, i1, j0, j1 = _cells(o["u0"], o["u1"], min(o["plane"], o["plane"] + s * 2.0),
                                        max(o["plane"], o["plane"] + s * 2.0))
            else:
                i0, i1, j0, j1 = _cells(min(o["plane"], o["plane"] + s * 2.0), max(o["plane"], o["plane"] + s * 2.0),
                                        o["u0"], o["u1"])
            blk = furn[i0:i1, j0:j1]
            if blk.any():
                ii, jj = np.argwhere(blk)[0]
                who = names.get(((i0 + ii) - (i0 + ii) % 2, (j0 + jj) - (j0 + jj) % 2), "furniture")
                problems.append(f"doorway {o['axis']}={o['plane']} @{(o['u0'] + o['u1']) / 2:.1f}: "
                                f"{who} within 2 studs of the opening")
    return problems, zone


def check(objs_by_floor, out_dir=None):
    report = {}
    for floor, objs in objs_by_floor.items():
        walls, furn, names = rasterise(objs, floor)
        blocked = dilate(walls | furn, RADIUS)
        start = (1.0, -D / 2 + 2.5) if floor == 0 else ((STAIR_X0 + STAIR_X1) / 2, STAIR_Y1 + 1.8)
        seen = flood(blocked, _idx(*start))
        bad = [(name, pts[0]) for name, pts, tol in targets(objs, floor)
               if not any(_near_ok(seen, x, y, tol) for x, y in pts)]
        swing, zone = door_swings(floor, furn, names)
        report[floor] = {"unreachable": [n for n, _ in bad], "door_problems": swing}
        if out_dir:
            _plan(walls | furn, blocked, seen, zone, bad, f"{out_dir}/walkability_{'ground' if floor == 0 else 'upper'}.png")
    return report


def _plan(solid, blocked, seen, zone, bad, path, scale=4):
    img = np.ones((NY, NX, 4), np.float32)
    img[..., :3] = 0.92
    img[blocked.T, :3] = (0.85, 0.78, 0.66)
    t = seen.T
    img[t, :3] = (0.55, 0.85, 0.55)
    img[zone.T, :3] = (0.98, 0.85, 0.3)
    img[solid.T, :3] = (0.2, 0.2, 0.22)
    for _, (x, y) in bad:
        i, j = _idx(x, y)
        img[max(j - 2, 0):j + 3, max(i - 2, 0):i + 3, :3] = (0.9, 0.1, 0.1)
    img = np.repeat(np.repeat(img, scale, 0), scale, 1)
    h, w = img.shape[:2]
    im = bpy.data.images.new("walk", w, h, alpha=True)
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
