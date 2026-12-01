"""
The training center's floor plan (metres; X east, Y north, entrance on the south) and the
building shell generated from it.

Every space is a rectangle on a 1 m grid. Walls are not drawn by hand: the plan is rasterised
and a wall is placed on every boundary between two different spaces (hallways and the lobby
count as one open circulation space), as tall as the taller side, with each side finished
for the room it faces and metal cladding wherever it is exposed outside. Doors are cut
automatically (every room gets a door on its longest edge facing a hallway; extra doors,
control-room windows, roll-up doors and window bands come from the tables below). Every
space gets a floor, a roof slab with a ceiling finish, light fixtures and a door sign.
"""

import math

from house.core import Piece, ring, wall, wall_box

WALL_T = 0.3
CIRC = ("corridor", "lobby")


class Space:
    def __init__(self, sid, name, rect, h, kind="room", floor="Epoxy_Grey", finish="Panel_White", ceiling=None,
                 windows=None, holes=(), equip=None, sign=True, circle=None, roof=None):
        self.id, self.name, self.rect, self.h, self.kind = sid, name, rect, h, kind
        self.floor, self.finish, self.windows, self.holes = floor, finish, windows, list(holes)
        self.ceiling = ceiling or ("Ceiling_Tile" if h <= 6 else "Metal_Deck")
        self.equip, self.sign = equip, sign
        self.circle = circle  # (cx, cy, r): a round space (its rect is only the bounding box)
        self.roof = roof      # None = flat, "vault" = barrel vault, "dome" = shallow dome

    @property
    def key(self):
        return "circ" if self.kind in CIRC else self.id

    @property
    def area(self):
        x0, x1, y0, y1 = self.rect
        return (x1 - x0) * (y1 - y0)


def S(*a, **k):
    return Space(*a, **k)


SPACES = [
    # ------------------------------------------------------------------ circulation
    S("C_spine", "Main Concourse", (-120, 120, -3, 3), 6.0, "corridor", "Terrazzo", sign=False),
    S("C_wn", "West Hall N", (-63, -57, 3, 68), 5.0, "corridor", "Terrazzo", sign=False),
    S("C_ws", "West Hall S", (-63, -57, -68, -3), 5.0, "corridor", "Terrazzo", sign=False),
    S("C_cn", "Central Hall N", (-3, 3, 3, 68), 5.0, "corridor", "Terrazzo", sign=False),
    S("C_cs", "Central Hall S", (-3, 3, -68, -3), 5.0, "corridor", "Terrazzo", sign=False),
    S("C_en", "East Hall N", (57, 63, 3, 68), 5.0, "corridor", "Terrazzo", sign=False),
    S("C_es", "East Hall S", (57, 63, -68, -3), 5.0, "corridor", "Terrazzo", sign=False),
    S("C_sw", "Corridor SW", (-120, -63, -35, -31), 4.5, "corridor", "Terrazzo", sign=False),
    S("C_sc", "Corridor SC", (-57, -3, -35, -31), 4.5, "corridor", "Terrazzo", sign=False),
    S("C_se", "Corridor SE", (3, 57, -35, -31), 4.5, "corridor", "Terrazzo", sign=False),
    S("C_see", "Corridor SE2", (63, 120, -35, -31), 4.5, "corridor", "Terrazzo", sign=False),
    S("Lobby", "Dome Rotunda", (-28, 28, -124, -68), 9.0, "lobby", "Terrazzo", "Panel_White", circle=(0, -96, 28),
      sign=False),
    # ------------------------------------------------------------------ north-west: water
    S("NBL", "Neutral Buoyancy Lab", (-120, -63, 3, 68), 22.0, floor="Epoxy_Grey", holes=[(-112, -74, 14, 58)],
      windows="high", equip="nbl", roof="vault"),
    # ------------------------------------------------------------------ south-west: suits & chambers
    S("SuitLab", "EVA Suit Lab", (-120, -95, -31, -3), 7.0, windows="band", equip="suit_lab"),
    S("Vacuum", "Thermal Vacuum Chamber", (-95, -75, -31, -3), 14.0, equip="vacuum", roof="vault"),
    S("EVATools", "EVA Tool Lab", (-75, -63, -31, -3), 6.0, equip="tool_lab"),
    S("WaterSurvival", "Water Survival & Egress", (-120, -90, -68, -35), 12.0, holes=[(-114, -96, -62, -42)],
      windows="high", equip="water_survival"),
    S("Altitude", "Altitude Chamber", (-90, -75, -68, -35), 8.0, equip="altitude"),
    S("Lockers", "Locker Rooms", (-75, -63, -68, -35), 4.5, floor="Tile_Floor_M", equip="lockers"),
    # ------------------------------------------------------------------ north centre-left: motion
    S("Centrifuge", "Human Centrifuge", (-57, -12, 20, 68), 16.0, floor="Epoxy_Blue", equip="centrifuge", roof="dome"),
    S("TestControl", "Centrifuge Control", (-12, -3, 20, 68), 6.0, floor="Carpet_Tile", equip="test_control"),
    S("MAT", "Multi-Axis Trainer", (-57, -30, 3, 20), 14.0, floor="Epoxy_Blue", equip="mat", roof="vault"),
    S("Vestibular", "Vestibular Lab", (-30, -3, 3, 20), 6.0, floor="Rubber_Floor", equip="vestibular"),
    # ------------------------------------------------------------------ north centre-right: vehicles
    S("Mockup", "Spacecraft Mockup Hall", (3, 57, 28, 68), 24.0, floor="Epoxy_Grey", windows="high", equip="mockup",
      roof="vault"),
    S("FlightSim", "Flight Simulators", (3, 30, 3, 28), 10.0, floor="Carpet_Tile", equip="flight_sim"),
    S("Robotics", "Robotics Lab", (30, 57, 3, 28), 12.0, equip="robotics"),
    # ------------------------------------------------------------------ north-east: surface
    S("Lunar", "Lunar & Mars Surface Yard", (63, 120, 28, 68), 18.0, floor="Regolith", windows="high", equip="lunar",
      roof="vault"),
    S("VRLab", "VR Training Lab", (63, 90, 3, 28), 8.0, floor="Rubber_Floor", equip="vr"),
    S("AirBearing", "Air-Bearing Floor", (90, 120, 3, 28), 9.0, floor="Epoxy_Black", equip="air_bearing"),
    # ------------------------------------------------------------------ south centre-left: operations
    S("MissionControl", "Mission Control", (-57, -25, -31, -3), 9.0, floor="Carpet_Tile", finish="Panel_Dark",
      equip="mission_control"),
    S("Analytics", "Analytics & Data Lab", (-25, -3, -31, -3), 5.0, floor="Carpet_Tile", equip="analytics"),
    S("Auditorium", "Briefing Auditorium", (-57, -32, -68, -35), 10.0, floor="Carpet_Tile", finish="Panel_Dark",
      equip="auditorium"),
    S("ClassA", "Classroom A", (-32, -20, -68, -35), 4.5, floor="Carpet_Tile", windows="band", equip="classroom"),
    S("ClassB", "Classroom B", (-20, -10, -68, -35), 4.5, floor="Carpet_Tile", windows="band", equip="classroom"),
    S("Server", "Server Room", (-10, -3, -68, -35), 4.5, floor="Raised_Floor", equip="server"),
    # ------------------------------------------------------------------ south centre-right: health
    S("Gym", "Fitness Center", (3, 30, -31, -3), 8.0, floor="Rubber_Floor", equip="gym"),
    S("Recovery", "Recovery & Rehab", (30, 57, -31, -3), 5.0, floor="Vinyl_Med", equip="recovery"),
    S("Medical", "Flight Medicine Clinic", (3, 22, -68, -35), 4.5, floor="Vinyl_Med", windows="band", equip="medical"),
    S("Isolation", "Isolation Habitat", (22, 42, -68, -35), 12.0, equip="isolation", roof="vault"),
    S("CrewQuarters", "Crew Quarters", (42, 57, -68, -35), 4.5, floor="Carpet_Tile", windows="band", equip="quarters"),
    # ------------------------------------------------------------------ south-east: life
    S("Cafeteria", "Cafeteria", (63, 95, -31, -3), 7.0, floor="Terrazzo", windows="band", equip="cafeteria"),
    S("Kitchen", "Kitchen", (95, 120, -31, -3), 5.0, floor="Tile_Floor_M", windows="band", equip="kitchen"),
    S("Lounge", "Crew Lounge & Library", (63, 85, -68, -35), 5.0, floor="Carpet_Tile", windows="band",
      equip="lounge"),
    S("Offices", "Training Offices", (85, 105, -68, -35), 4.5, floor="Carpet_Tile", windows="band", equip="offices"),
    S("Workshop", "Fabrication Workshop", (105, 120, -68, -35), 8.0, equip="workshop"),
]
BY_ID = {s.id: s for s in SPACES}

EXTRA_DOORS = [("TestControl", "Centrifuge"), ("MissionControl", "Analytics"), ("Kitchen", "Cafeteria"),
               ("Gym", "Recovery"), ("Lockers", "Altitude"), ("SuitLab", "Vacuum"), ("Vacuum", "EVATools")]
GLASS_WALLS = [("TestControl", "Centrifuge"), ("Vestibular", "MAT"), ("Kitchen", "Cafeteria")]
# room, side ("N","S","E","W"), width, height: big roll-up doors to the outside
ROLLUP = [("NBL", "W", 8, 10), ("Mockup", "N", 12, 16), ("Lunar", "N", 10, 12), ("Workshop", "E", 6, 6),
          ("Kitchen", "E", 4, 4)]

X0, X1, Y0, Y1 = -125, 125, -97, 73
SIGNS = []    # (text, location, yaw, size)
LIGHTS = []   # (space, location, size_x, size_y, power)


# ----------------------------------------------------------------------------------- the grid
def rasterise():
    grid = {}
    for s in SPACES:
        x0, x1, y0, y1 = s.rect
        for x in range(x0, x1):
            for y in range(y0, y1):
                if s.circle and math.hypot(x + 0.5 - s.circle[0], y + 0.5 - s.circle[1]) > s.circle[2]:
                    continue
                grid[(x, y)] = s
    return grid


def boundaries(grid):
    """Wall runs: (axis, plane, u0, u1, space_minus, space_plus); axis 'x' = wall on x=plane."""
    runs = []

    def key(s):
        return s.key if s else "outside"

    for x in range(X0, X1 + 1):  # walls on x = const, cells left (x-1) / right (x)
        cur = None
        for y in range(Y0, Y1 + 1):
            a, b = grid.get((x - 1, y)), grid.get((x, y))
            pair = (a, b) if key(a) != key(b) else None
            if cur and (pair is None or pair != cur[2]):
                runs.append(("x", x, cur[0], y, cur[2][0], cur[2][1]))
                cur = None
            if pair and cur is None:
                cur = (y, None, pair)
    for y in range(Y0, Y1 + 1):  # walls on y = const, cells below (y-1) / above (y)
        cur = None
        for x in range(X0, X1 + 1):
            a, b = grid.get((x, y - 1)), grid.get((x, y))
            pair = (a, b) if key(a) != key(b) else None
            if cur and (pair is None or pair != cur[2]):
                runs.append(("y", y, cur[0], x, cur[2][0], cur[2][1]))
                cur = None
            if pair and cur is None:
                cur = (x, None, pair)
    return runs


def side_of(run, space):
    """Compass side of `space` this wall run is on."""
    axis, plane, _, _, a, b = run
    if axis == "x":
        return "E" if space is a else "W"
    return "N" if space is a else "S"


# ----------------------------------------------------------------------------------- openings
def plan_openings(runs):
    """Returns {run index: [(u0, u1, z0, z1, kind)]}."""
    ops = {i: [] for i in range(len(runs))}
    circ_runs = {}
    for i, r in enumerate(runs):
        a, b = r[4], r[5]
        for s, o in ((a, b), (b, a)):
            if s and s.kind == "room" and o and o.kind in CIRC:
                circ_runs.setdefault(s.id, []).append(i)
    for sid, idx in circ_runs.items():  # one main door per room on its longest hallway edge
        s = BY_ID[sid]
        i = max(idx, key=lambda k: runs[k][3] - runs[k][2])
        u0, u1 = runs[i][2], runs[i][3]
        w = 3.6 if s.area > 500 else (2.4 if s.area > 150 else 1.8)
        w = min(w, (u1 - u0) - 1.0)
        m = (u0 + u1) / 2
        ops[i].append((m - w / 2, m + w / 2, 0.0, 2.7 if w < 3 else 3.2, "door"))
        o = runs[i][5] if runs[i][4] is s else runs[i][4]
        door_sign(runs[i], m, s, o)
        # big rooms get a second door on a long run
        if s.area > 900 and (u1 - u0) > 30:
            m2 = u0 + (u1 - u0) * 0.2
            ops[i].append((m2 - 1.2, m2 + 1.2, 0.0, 2.7, "door"))
    for a_id, b_id in EXTRA_DOORS:
        shared = [i for i, r in enumerate(runs) if {getattr(r[4], "id", None), getattr(r[5], "id", None)} == {a_id, b_id}]
        if shared:
            i = max(shared, key=lambda k: runs[k][3] - runs[k][2])
            m = runs[i][2] + 2.5
            ops[i].append((m - 0.9, m + 0.9, 0.0, 2.6, "door"))
    for a_id, b_id in GLASS_WALLS:
        for i, r in enumerate(runs):
            if {getattr(r[4], "id", None), getattr(r[5], "id", None)} == {a_id, b_id}:
                u0, u1 = r[2], r[3]
                ops[i].append((u0 + 5.0, u1 - 1.5, 1.1, 3.3, "glass"))
    for i, r in enumerate(runs):
        a, b = r[4], r[5]
        if (a is None) == (b is None):
            continue
        s = a or b
        u0, u1 = r[2], r[3]
        if s.kind == "corridor" and (u1 - u0) <= 7:  # hallway ends: glass exit doors
            ops[i].append((u0 + 0.6, u1 - 0.6, 0.0, 3.0, "glassdoor"))
            continue
        for rid, side, w, h in ROLLUP:
            if rid == s.id and side_of(r, s) == side and (u1 - u0) > w + 4:
                m = (u0 + u1) / 2
                ops[i].append((m - w / 2, m + w / 2, 0.0, h, "rollup"))
        if s.windows == "band":
            ops[i] += _band(u0, u1, 1.0, min(s.h - 0.8, 3.2), 2.4, 0.6, ops[i])
        elif s.windows == "high":
            ops[i] += _band(u0, u1, s.h - 5.0, s.h - 1.5, 6.0, 1.2, ops[i])
        elif s.windows == "curtain":
            if s.id == "Lobby" and side_of(r, s) == "S":
                m = (u0 + u1) / 2
                ops[i].append((m - 4, m + 4, 0.0, 3.4, "glassdoor"))
                ops[i] += _band(u0, m - 4.3, 0.3, s.h - 1.0, 3.0, 0.3, [])
                ops[i] += _band(m + 4.3, u1, 0.3, s.h - 1.0, 3.0, 0.3, [])
            else:
                ops[i] += _band(u0, u1, 0.3, s.h - 1.0, 3.0, 0.3, ops[i])
    return ops


def _band(u0, u1, z0, z1, pitch, pier, existing):
    out = []
    n = max(1, int((u1 - u0 - 1.0) // pitch))
    step = (u1 - u0) / n
    for k in range(n):
        a, b = u0 + k * step + pier / 2 + 0.25, u0 + (k + 1) * step - pier / 2 - 0.25
        if b - a < 0.6:
            continue
        if any(not (b < e0 - 0.3 or a > e1 + 0.3) for e0, e1, *_ in existing):
            continue
        out.append((a, b, z0, z1, "window"))
    return out


def door_sign(run, m, room, other):
    axis, plane = run[0], run[1]
    if not room.sign:
        return
    # the hallway side of the wall
    if axis == "x":
        sgn = 1 if other is run[5] else -1
        loc = (plane + sgn * (WALL_T / 2 + 0.03), m, 3.45)
        yaw = math.pi / 2 if sgn > 0 else -math.pi / 2
    else:
        sgn = 1 if other is run[5] else -1
        loc = (m, plane + sgn * (WALL_T / 2 + 0.03), 3.45)
        yaw = 0.0 if sgn < 0 else math.pi
    SIGNS.append((room.name.upper(), loc, yaw, 0.22))


# ----------------------------------------------------------------------------------- build
def build_walls(runs, ops):
    p = Piece("Walls", "Shell", kind="Shell")
    trim = Piece("Openings", "Shell", kind="Shell")
    for i, (axis, plane, u0, u1, a, b) in enumerate(runs):
        if (a is None and b is not None and b.circle) or (b is None and a is not None and a.circle):
            continue  # the glass drum (dome.py) encloses round spaces
        ha = a.h if a else 0.0
        hb = b.h if b else 0.0
        top = max(ha, hb) + 0.5
        face = (axis, plane, 1)  # +out = the b side
        openings = [(o[0], o[1], o[2], o[3]) for o in ops[i]]
        for s, sgn, h in ((a, -1, ha), (b, 1, hb)):
            fin = s.finish if s else "Cladding"
            out = sgn * WALL_T / 4
            if h > 0:
                wall(p, face, u0, u1, 0.0, h, openings, [(fin, WALL_T / 2, out, 0)])
                # skirting where the wall meets the floor; hallways get a darker wainscot band
                wall(p, face, u0, u1, 0.0, 0.12, openings, [("Skirting", 0.03, sgn * (WALL_T / 2 + 0.015), 0)])
                if s.kind in CIRC and h > 2:
                    wall(p, face, u0, u1, 0.12, 1.2, openings, [("Panel_Accent", 0.02, sgn * (WALL_T / 2 + 0.01), 0)])
                    wall(p, face, u0, u1, 1.2, 1.26, openings, [("Steel_Rail", 0.04, sgn * (WALL_T / 2 + 0.02), 0)])
            if top > h:
                wall(p, face, u0, u1, max(h, 0.0), top, openings, [("Cladding", WALL_T / 2, out, 0)])
        for u_0, u_1, z0, z1, kind in ops[i]:
            w, hgt = u_1 - u_0, z1 - z0
            u, zc = (u_0 + u_1) / 2, (z0 + z1) / 2
            for sgn in (-1, 1):
                ring(trim, "Steel_Frame", (axis, plane, sgn), u, zc, w, hgt, 0.08, 0.06, WALL_T / 2 + 0.03,
                     bottom=kind in ("window", "glass"))
            if kind in ("window", "glass"):
                wall_box(trim, "Glass", face, u, zc, w, 0.03, hgt, 0)
                n = max(1, int(hgt // 1.6))
                for k in range(1, n):
                    wall_box(trim, "Steel_Frame", face, u, z0 + hgt * k / n, w, 0.08, 0.06, 0)
                if kind == "window":
                    wall_box(trim, "Steel_Frame", face, u, z0 - 0.04, w + 0.1, WALL_T + 0.1, 0.08, 0)
            elif kind == "glassdoor":
                for sx in (-1, 1):  # automatic sliding glass leaves, parked open beside the opening
                    for out in (-(WALL_T / 2 + 0.12), WALL_T / 2 + 0.12):
                        wall_box(trim, "Glass", face, u + sx * (w * 0.75 + 0.05), zc, w / 2, 0.03, hgt - 0.1, out)
                        wall_box(trim, "Steel_Frame", face, u + sx * (w * 0.75 + 0.05), z0 + 0.05, w / 2, 0.06, 0.1,
                                 out)
                wall_box(trim, "Steel_Frame", face, u, z1 - 0.06, w, WALL_T, 0.12, 0)
            elif kind == "rollup":
                wall_box(trim, "Rollup", face, u, z1 - 0.6, w, 0.15, 1.2, 0)  # door rolled up in its housing
                wall_box(trim, "Safety_Yellow", face, u, 0.02, w, WALL_T, 0.04, 0)
                for sx in (-1, 1):
                    wall_box(trim, "Safety_Yellow", face, u + sx * (w / 2 + 0.15), 0.6, 0.25, WALL_T + 0.2, 1.2, 0)
            else:  # interior door: steel frame, leaves open flat against the wall
                wall_box(trim, "Steel_Frame", face, u, z1 + 0.05, w + 0.2, WALL_T + 0.04, 0.1, 0)
    return p, trim


def build_floors_roofs():
    fl = Piece("Floors", "Shell", kind="Shell")
    rf = Piece("Roofs", "Roof", kind="Shell")
    ce = Piece("Ceilings", "Roof", kind="Shell")
    for s in SPACES:
        x0, x1, y0, y1 = s.rect
        rects = [(x0, x1, y0, y1)]
        for hx0, hx1, hy0, hy1 in s.holes:
            nr = []
            for a0, a1, b0, b1 in rects:
                if hx1 <= a0 or hx0 >= a1 or hy1 <= b0 or hy0 >= b1:
                    nr.append((a0, a1, b0, b1))
                    continue
                if hx0 > a0:
                    nr.append((a0, hx0, b0, b1))
                if hx1 < a1:
                    nr.append((hx1, a1, b0, b1))
                if hy0 > b0:
                    nr.append((max(a0, hx0), min(a1, hx1), b0, hy0))
                if hy1 < b1:
                    nr.append((max(a0, hx0), min(a1, hx1), hy1, b1))
            rects = nr
        if s.circle:
            cx, cy, r = s.circle
            fl.cyl(s.floor, r + 0.3, 0.3, (cx, cy, -0.3), seg=128, smooth=False)
            LIGHTS.append((s, (cx, cy, 20.0), r, r, 9000.0))
            continue
        for a0, a1, b0, b1 in rects:
            fl.box(s.floor, (a1 - a0, b1 - b0, 0.3), ((a0 + a1) / 2, (b0 + b1) / 2, -0.15))
        if s.roof:
            _shaped_roof(rf, s)
        rf.box("Roof_Membrane", (x1 - x0 - 0.02, y1 - y0 - 0.02, 0.5), ((x0 + x1) / 2, (y0 + y1) / 2, s.h + 0.25))
        ce.box(s.ceiling, (x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, s.h - 0.025))
        _fixtures(ce, s)
        LIGHTS.append((s, ((x0 + x1) / 2, (y0 + y1) / 2, s.h - 0.4), (x1 - x0) * 0.8, (y1 - y0) * 0.8,
                       min(40000.0, s.area * (4.0 if s.h < 7 else 9.0))))
    # rooftop plant: air handlers and vents on the big halls
    for sid in ("Cafeteria", "Gym", "MissionControl", "Auditorium", "Kitchen"):
        s = BY_ID[sid]
        x0, x1, y0, y1 = s.rect
        for k in range(3):
            cx = x0 + (x1 - x0) * (0.25 + 0.25 * k)
            cy = y0 + (y1 - y0) * (0.3 if k % 2 else 0.65)
            rf.box("Cladding", (6, 3, 2.4), (cx, cy, s.h + 1.7), bevel=0.05, seg=1)
            rf.cyl("Steel_Frame", 0.9, 0.5, (cx + 1.8, cy, s.h + 2.9), seg=16)
            rf.cyl("Steel_Frame", 0.9, 0.5, (cx - 1.8, cy, s.h + 2.9), seg=16)
    return fl, rf, ce


def _shaped_roof(p, s):
    """Curved roofs on the big halls: a standing-seam barrel vault across the short span with a
    glazed ridge, or a shallow ribbed dome with a lantern (centrifuge)."""
    x0, x1, y0, y1 = s.rect
    z = s.h + 0.5
    if s.roof == "vault":
        along = "x" if (x1 - x0) >= (y1 - y0) else "y"
        a0, a1, b0, b1 = (x0, x1, y0, y1) if along == "x" else (y0, y1, x0, x1)
        span = b1 - b0
        rise = min(8.0, span * 0.16)
        n = 24
        prof = [(b0 - 0.4, z - 0.3)] + [(b0 + span * k / n, z + rise * math.sin(math.pi * k / n)) for k in range(n + 1)]
        prof += [(b1 + 0.4, z - 0.3)]
        p.prism("Roof_Metal", prof, along, a0 - 0.4, a1 + 0.4, smooth=True)
        # glazed ridge strip and ribs
        bc = (b0 + b1) / 2
        for k in range(int((a1 - a0) / 6) + 1):
            a = a0 + k * (a1 - a0) / max(1, int((a1 - a0) / 6))
            pts = [(b0 - 0.4 + (span + 0.8) * t / 16, z + 0.06 + rise * math.sin(math.pi * t / 16)) for t in range(17)]
            p.tube("Steel_White", [(a, b, zz) if along == "x" else (b, a, zz) for b, zz in pts], 0.12, seg=6,
                   cap=False)
        w = span * 0.12
        ridge = [(bc - w, z + rise * math.sin(math.pi * (0.5 - w / span)) + 0.05),
                 (bc, z + rise + 0.45), (bc + w, z + rise * math.sin(math.pi * (0.5 + w / span)) + 0.05)]
        p.prism("Glass", ridge, along, a0 + 1, a1 - 1)
    elif s.roof == "dome":
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        R = min(x1 - x0, y1 - y0) / 2 - 0.5
        rise = R * 0.38
        n = 20
        prof = [(R * math.cos(math.pi / 2 * k / n), z + rise * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
        prof[-1] = (2.4, prof[-1][1])
        p.lathe("Roof_Metal", prof[:-1] + [(2.4, z + rise * 0.995)], c=(cx, cy, 0), seg=96, cap0=False, cap1=False)
        for k in range(24):
            a = 2 * math.pi * k / 24
            p.tube("Steel_White", [(cx + rr * math.cos(a), cy + rr * math.sin(a), zz + 0.08) for rr, zz in prof[:-1]],
                   0.14, seg=6, cap=False)
        p.lathe("Glass", [(2.5, z + rise - 0.1), (2.5, z + rise + 1.6), (0.0, z + rise + 2.6)], c=(cx, cy, 0), seg=32,
                cap0=False)
        p.tube("Steel_White", [(cx + R * math.cos(a), cy + R * math.sin(a), z + 0.1)
                               for a in [2 * math.pi * k / 96 for k in range(97)]], 0.35, seg=8, cap=False)


def _fixtures(p, s):
    x0, x1, y0, y1 = s.rect
    z = s.h - 0.05
    if s.h <= 7:  # linear LED panels
        nx, ny = max(1, int((x1 - x0) / 4)), max(1, int((y1 - y0) / 3))
        along_x = (x1 - x0) < (y1 - y0) if s.kind == "corridor" else False
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny
                size = (0.25, 1.4, 0.05) if along_x else (1.4, 0.25, 0.05)
                p.box("Light_Panel", size, (cx, cy, z - 0.025))
    else:  # high-bay round fixtures
        nx, ny = max(1, int((x1 - x0) / 7)), max(1, int((y1 - y0) / 7))
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny
                p.cyl("Steel_Frame", 0.03, 1.2, (cx, cy, z - 1.2), seg=6)
                p.lathe("Steel_Frame", [(0.08, z - 1.2), (0.5, z - 1.6), (0.55, z - 1.7)], c=(cx, cy, 0), seg=20,
                        cap0=True, cap1=False)
                p.cyl("Light_Panel", 0.5, 0.03, (cx, cy, z - 1.72), seg=20)
