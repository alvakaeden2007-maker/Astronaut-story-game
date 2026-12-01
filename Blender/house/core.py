"""
Dimensions, the room plan, and the mesh toolkit every other module builds with.

Units are studs (1 Blender unit = 1 stud, a door is 4 x 8, a storey 11). The house faces -Y.
A Piece is one exported object: a bmesh in local coordinates with any number of materials, placed
at `loc` and turned `rot` radians about Z. Furniture is modelled with its front facing -Y.
"""

import math
import random

import bpy  # noqa: F401,I001  (bmesh needs bpy loaded first)
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils import noise as mnoise

# ---------------------------------------------------------------------------------------------
# dimensions
# ---------------------------------------------------------------------------------------------
FLOOR = 11.0  # storey height
BASE = 1.2  # foundation height; the ground floor structure sits on it
W, D = 48.0, 34.0  # main block footprint
EXT = 0.8  # exterior wall: 0.3 siding + 0.5 interior finish
TOP = BASE + 2 * FLOOR  # wall plate
RISE = 9.0  # main roof rise
OVER = 1.6  # roof overhang
GX0, GX1 = W / 2, W / 2 + 22.0  # two-car garage wing
GY0, GY1 = -D / 2, -D / 2 + 24.0
GTOP = 11.5
GRISE = 5.5
IN_X, IN_Y = W / 2 - EXT, D / 2 - EXT  # inner faces of the exterior walls
F0 = BASE + 0.1  # ground floor finish (furniture stands here)
F1 = BASE + FLOOR + 0.1  # upper floor finish
CEIL0 = BASE + FLOOR - 0.6  # ground floor ceiling (underside of the upper floor slab)
CEIL1 = TOP - 0.4  # upper floor ceiling
STAIR_X0, STAIR_X1 = 2.25, 5.75
STAIR_Y0, STAIR_N, STAIR_RUN = -6.0, 15, 1.1
STAIR_Y1 = STAIR_Y0 + STAIR_N * STAIR_RUN
STAIR_RISE = FLOOR / STAIR_N
SILL0 = F0 + 2.9  # window sills
SILL1 = F1 + 2.9
DOOR_H = 8.0

FRONT = ("y", -D / 2, -1)
BACK = ("y", D / 2, 1)
LEFT = ("x", -W / 2, -1)
RIGHT = ("x", W / 2, 1)

LAYERS = ["Ground", "GroundFurniture", "Upper", "UpperFurniture", "Roof", "Garage", "Yard", "Lot"]
EXPORT_LAYERS = [n for n in LAYERS if n != "Lot"]

# ---------------------------------------------------------------------------------------------
# rooms: (x0, x1, y0, y1) measured to partition centrelines, floor finish, wall paint
# ---------------------------------------------------------------------------------------------
ROOMS = {
    0: {
        "Living": ((-IN_X, -4, -IN_Y, 3), "Wood_Oak", "Paint_Greige"),
        "Dining": ((-IN_X, -4, 3, IN_Y), "Wood_Oak", "Paint_Sage"),
        "Hall": ((-4, 6, -IN_Y, IN_Y), "Wood_Oak", "Paint_Greige"),
        "Office": ((6, IN_X, -IN_Y, -1), "Wood_Oak", "Paint_Navy"),
        "Kitchen": ((6, IN_X, -1, IN_Y), "Tile_Floor", "Paint_White"),
    },
    1: {
        "Master": ((-IN_X, -4, -IN_Y, 4), "Carpet_Grey", "Paint_Mist"),
        "MasterBath": ((-IN_X, -12, 4, IN_Y), "Tile_Bath", "Paint_White"),
        "HallBath": ((-12, -4, 4, IN_Y), "Tile_Bath", "Paint_Aqua"),
        "Landing": ((-4, 6, -IN_Y, IN_Y), "Wood_Oak", "Paint_Greige"),
        "KidsRoom": ((6, IN_X, -IN_Y, -1), "Carpet_Beige", "Paint_Sky"),
        "GuestRoom": ((6, IN_X, -1, IN_Y), "Carpet_Beige", "Paint_Blush"),
    },
}


def room_at(floor, x, y):
    for name, ((x0, x1, y0, y1), _, _) in ROOMS[floor].items():
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    return None


def paint_at(floor, x, y):
    r = room_at(floor, x, y)
    return ROOMS[floor][r][2] if r else "Paint_White"


# ---------------------------------------------------------------------------------------------
# pieces
# ---------------------------------------------------------------------------------------------
PIECES = []
LIGHTS = []  # dicts: name, type, pos, energy, color, radius, size, rot, room
_NAMES = {}


def unique(name):
    n = _NAMES.get(name, 0)
    _NAMES[name] = n + 1
    return name if n == 0 else f"{name}_{n + 1}"


def M(center=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))


class Piece:
    def __init__(self, name, layer, loc=(0, 0, 0), rot=0.0, kind="Furniture", room=None):
        self.name = unique(name)
        self.layer = layer
        self.loc = Vector(loc)
        self.rot = rot
        self.kind = kind
        self.room = room
        self.bm = bmesh.new()
        self.mats = []
        self.solidify = 0.0
        self.scale = 1.0  # object scale (the training center reuses stud-scale furniture in metres)
        self.extra = {}
        PIECES.append(self)

    # -- frames -------------------------------------------------------------------------------
    def world(self, p):
        c, s = math.cos(self.rot), math.sin(self.rot)
        return Vector((self.loc.x + c * p[0] - s * p[1], self.loc.y + s * p[0] + c * p[1], self.loc.z + p[2]))

    def light(self, name, p, energy, color=(1.0, 0.8, 0.58), radius=0.3, kind="POINT", **kw):
        LIGHTS.append(dict(name=name, type=kind, pos=tuple(self.world(p)), energy=energy, color=color,
                           radius=radius, room=self.room, owner=self.name, **kw))

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _tag(self, faces, mat, smooth):
        mi = self._mi(mat)
        for f in faces:
            f.material_index = mi
            f.smooth = smooth
        return faces

    @staticmethod
    def _faces(verts):
        return list({f for v in verts if v.is_valid for f in v.link_faces})

    # -- primitives ---------------------------------------------------------------------------
    def box(self, mat, size, c=(0, 0, 0), bevel=0.0, seg=1, rot=(0, 0, 0), smooth=None, taper=1.0, taper_y=None):
        bm = self.bm
        verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        if taper != 1.0 or taper_y is not None:
            for v in verts:
                if v.co.z > 0:
                    v.co.x *= taper
                    v.co.y *= taper if taper_y is None else taper_y
        bmesh.ops.transform(bm, matrix=M(c, rot, size), verts=verts)
        vs = set(verts)
        if bevel > 0:
            edges = list({e for v in verts for e in v.link_edges})
            r = bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, min(size) * 0.49), offset_type="OFFSET", segments=seg,
                                profile=0.5, affect="EDGES", clamp_overlap=True)
            vs |= set(r["verts"])
        if smooth is None:
            smooth = bevel > 0 and seg >= 3
        return self._tag(self._faces(vs), mat, smooth)

    def cyl(self, mat, r, h, base=(0, 0, 0), seg=16, r2=None, rot=(0, 0, 0), scale=(1, 1), smooth=True):
        mat4 = M(base, rot) @ Matrix.Translation((0, 0, h / 2)) @ Matrix.Diagonal((scale[0], scale[1], 1, 1))
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                                    radius2=r if r2 is None else max(r2, 0.001), depth=h, matrix=mat4)
        return self._tag(self._faces(res["verts"]), mat, smooth)

    def sphere(self, mat, r, c=(0, 0, 0), scale=(1, 1, 1), seg=16, rings=10, rot=(0, 0, 0), smooth=True):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r, matrix=M(c, rot, scale))
        return self._tag(self._faces(res["verts"]), mat, smooth)

    def lathe(self, mat, prof, c=(0, 0, 0), seg=24, scale=(1, 1), rot=(0, 0, 0), smooth=True, cap0=True, cap1=True):
        """Revolve [(radius, z), ...] about local Z. Outer walls going up face out; walls coming
        back down at a smaller radius face the axis (hollow vessels)."""
        bm = self.bm
        mat4 = M(c, rot)
        rings = []
        for r, z in prof:
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                ring.append(bm.verts.new(mat4 @ Vector((max(r, 0.0005) * math.cos(a) * scale[0],
                                                       max(r, 0.0005) * math.sin(a) * scale[1], z))))
            rings.append(ring)
        faces = []
        for A, B in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
        if cap0:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
        if cap1:
            faces.append(bm.faces.new(rings[-1]))
        return self._tag(faces, mat, smooth)

    def tube(self, mat, pts, r, seg=8, cap=True, smooth=True, radii=None):
        """Sweep a circle along a polyline (handles, rails, faucets, chandelier arms)."""
        bm = self.bm
        pts = [Vector(p) for p in pts]
        n = len(pts)
        tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
        t0 = tans[0]
        up = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
        nrm = (up - t0 * up.dot(t0)).normalized()
        prev = t0
        rings = []
        for i, p in enumerate(pts):
            t = tans[i]
            ax = prev.cross(t)
            if ax.length > 1e-6:
                nrm = Matrix.Rotation(prev.angle(t), 3, ax.normalized()) @ nrm
            prev = t
            b = t.cross(nrm)
            rr = radii[i] if radii else r
            rings.append([bm.verts.new(p + (nrm * math.cos(a) + b * math.sin(a)) * rr)
                          for a in (2 * math.pi * k / seg for k in range(seg))])
        faces = []
        for A, B in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
        if cap:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
        return self._tag(faces, mat, smooth)

    def prism(self, mat, profile, axis, a0, a1, smooth=False):
        """Extrude a closed 2D profile [(u, z), ...] along X or Y from a0 to a1 (roofs, rakes)."""
        bm = self.bm
        n = len(profile)
        if axis == "x":
            pts = [(a0, u, z) for u, z in profile] + [(a1, u, z) for u, z in profile]
        else:
            pts = [(u, a0, z) for u, z in profile] + [(u, a1, z) for u, z in profile]
        vs = [bm.verts.new(p) for p in pts]
        idx = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        idx += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if axis == "y":
            idx = [tuple(reversed(f)) for f in idx]
        faces = [bm.faces.new([vs[i] for i in f]) for f in idx]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return self._tag(faces, mat, smooth)

    def softbox(self, mat, size, c=(0, 0, 0), rot=(0, 0, 0), round_=0.5, puff=0.0, n=6, squash=None):
        """A box blended toward a sphere (cushions, pillows, mattresses, appliances with soft
        corners). puff pinches the edges of the local-Y (thin) axis like a stuffed pillow."""
        bm = self.bm
        dirs = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
                ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
                ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
        mat4 = M(c, rot)
        allv, faces = [], []
        for nv, av, bv in dirs:
            nv, av, bv = Vector(nv), Vector(av), Vector(bv)
            grid = []
            for i in range(n + 1):
                row = []
                for j in range(n + 1):
                    p = nv + av * (2 * i / n - 1) + bv * (2 * j / n - 1)
                    x, y, z = p
                    s = Vector((x * math.sqrt(max(0, 1 - y * y / 2 - z * z / 2 + y * y * z * z / 3)),
                                y * math.sqrt(max(0, 1 - z * z / 2 - x * x / 2 + z * z * x * x / 3)),
                                z * math.sqrt(max(0, 1 - x * x / 2 - y * y / 2 + x * x * y * y / 3))))
                    q = p.lerp(s, round_)
                    if puff:
                        q.y *= 1 - puff * max(abs(q.x), abs(q.z)) ** 4
                    if squash:
                        q.z *= 1 - squash * max(0.0, q.z)
                    q = Vector((q.x * size[0] / 2, q.y * size[1] / 2, q.z * size[2] / 2))
                    v = bm.verts.new(mat4 @ q)
                    row.append(v)
                    allv.append(v)
                grid.append(row)
            for i in range(n):
                for j in range(n):
                    faces.append(bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])))
        bmesh.ops.remove_doubles(bm, verts=allv, dist=1e-5)
        return self._tag([f for f in faces if f.is_valid], mat, True)

    def lump(self, mat, r, c, seed=0, rough=0.35, freq=1.2, subd=2, scale=(1, 1, 1)):
        """A noise-displaced sphere: bushes, tree canopy clumps, bean bags."""
        bm = self.bm
        res = bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=1.0)
        off = Vector((seed * 7.31, seed * 3.17, seed * 5.93))
        for v in res["verts"]:
            d = v.co.normalized()
            k = 1 + rough * mnoise.noise(d * freq + off) + rough * 0.4 * mnoise.noise(d * freq * 3 + off)
            v.co = Vector((d.x * r * scale[0] * k + c[0], d.y * r * scale[1] * k + c[1], d.z * r * scale[2] * k + c[2]))
        return self._tag(self._faces(res["verts"]), mat, True)

    def sheet(self, mat, fn, nu, nv, smooth=True):
        """A grid surface: fn(u, v) -> (x, y, z) for u, v in [0, 1] (curtains, duvets, towels)."""
        bm = self.bm
        grid = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        faces = [bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
                 for i in range(nu) for j in range(nv)]
        return self._tag(faces, mat, smooth)

    def basin(self, mat, size, c, rim=0.25, depth=None, bevel=0.08, taper=0.85):
        """A rounded box with a hollow top: tubs, sinks, planters."""
        bm = self.bm
        faces = self.box(mat, size, c, bevel=bevel, seg=3, smooth=True)
        top = max((f for f in faces if f.is_valid and f.normal.z > 0.99), key=lambda f: f.calc_center_median().z)
        bmesh.ops.inset_individual(bm, faces=[top], thickness=rim, depth=0.0)
        r = bmesh.ops.extrude_face_region(bm, geom=[top])
        nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        nf = [g for g in r["geom"] if isinstance(g, bmesh.types.BMFace)]
        d = depth if depth is not None else size[2] * 0.8
        bmesh.ops.translate(bm, vec=(0, 0, -d), verts=nv)
        cen = sum((v.co for v in nv), Vector()) / len(nv)
        bmesh.ops.scale(bm, vec=(taper, taper, 1), space=Matrix.Translation(-cen), verts=nv)
        side = self._faces(nv)
        for f in nf + side:
            if f.is_valid:
                f.material_index = self._mi(mat)
                f.smooth = True
        return faces

    # -- output -------------------------------------------------------------------------------
    def finish(self, coll, parent, get_mat):
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        has_smooth = any(f.smooth for f in self.bm.faces)
        self.bm.free()
        for m in self.mats:
            me.materials.append(get_mat(m))
        ob = bpy.data.objects.new(self.name, me)
        coll.objects.link(ob)
        ob.parent = parent
        ob.location = self.loc
        ob.rotation_euler = (0, 0, self.rot)
        if self.scale != 1.0:
            ob.scale = (self.scale, self.scale, self.scale)
        if self.solidify:
            s = ob.modifiers.new("Solidify", "SOLIDIFY")
            s.thickness = self.solidify
            s.offset = 0.0
        if has_smooth:
            wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
            wn.keep_sharp = True
            wn.weight = 50
        ob["kind"] = self.kind
        if self.room:
            ob["room"] = self.room
        for k, v in self.extra.items():
            ob[k] = v
        return ob


def place(name, layer, x, y, z, k=0.0, room=None, kind="Furniture"):
    """A piece turned k quarter-turns (k may be fractional) - its -Y front ends up facing k*90 deg CCW."""
    return Piece(name, layer, (x, y, z), k * math.pi / 2, kind=kind, room=room)


# ---------------------------------------------------------------------------------------------
# wall helpers (face = (axis, plane, outward sign))
# ---------------------------------------------------------------------------------------------
def fpt(face, u, z, out):
    """World point on a wall: u along it, z height, `out` along its outward normal."""
    axis, plane, sign = face
    return (u, plane + sign * out, z) if axis == "y" else (plane + sign * out, u, z)


def wall_box(p, mat, face, u, z, su, sn, sz, out, tilt=0.0, **kw):
    axis, plane, sign = face
    if axis == "y":
        return p.box(mat, (su, sn, sz), (u, plane + sign * out, z), rot=(tilt * sign, 0, 0), **kw)
    return p.box(mat, (sn, su, sz), (plane + sign * out, u, z), rot=(0, -tilt * sign, 0), **kw)


def ring(p, mat, face, u, zc, w, h, bar, depth, out, bottom=True, bevel=0.0):
    wall_box(p, mat, face, u, zc + h / 2 + bar / 2, w + 2 * bar, depth, bar, out, bevel=bevel, seg=2)
    if bottom:
        wall_box(p, mat, face, u, zc - h / 2 - bar / 2, w + 2 * bar, depth, bar, out, bevel=bevel, seg=2)
    for s in (-1, 1):
        wall_box(p, mat, face, u + s * (w / 2 + bar / 2), zc, bar, depth, h, out, bevel=bevel, seg=2)


def wall(p, face, u0, u1, z0, z1, openings, skins, base_z=None, crown=True):
    """A wall u0..u1 x z0..z1 with rectangular holes [(u0, u1, z0, z1)], built from strips.
    skins: [(material, thickness, out, room_side)]; room_side (+1/-1 along the face normal, or 0)
    marks the finished surface that gets a baseboard (at base_z) and crown moulding (at z1)."""
    cuts = {u0, u1}
    for ou0, ou1, _, _ in openings:
        cuts |= {min(max(ou0, u0), u1), min(max(ou1, u0), u1)}
    cuts = sorted(cuts)
    for a, c in zip(cuts, cuts[1:]):
        if c - a < 1e-4:
            continue
        m = (a + c) / 2
        spans = [(z0, z1)]
        for ou0, ou1, oz0, oz1 in openings:
            if ou0 < m < ou1:
                nxt = []
                for za, zb in spans:
                    if oz0 > za:
                        nxt.append((za, min(zb, oz0)))
                    if oz1 < zb:
                        nxt.append((max(za, oz1), zb))
                spans = [(za, zb) for za, zb in nxt if zb - za > 1e-4]
        for za, zb in spans:
            for mat, t, out, side in skins:
                wall_box(p, mat, face, m, (za + zb) / 2, c - a, t, zb - za, out)
                if not side:
                    continue
                surf = out + side * t / 2
                if base_z is not None and abs(za - z0) < 1e-4:
                    wall_box(p, "Trim", face, m, base_z + 0.35, c - a, 0.12, 0.7, surf + side * 0.06, bevel=0.03, seg=2)
                if crown and abs(zb - z1) < 1e-4:
                    wall_box(p, "Trim", face, m, zb - 0.22, c - a, 0.22, 0.32, surf + side * 0.11, bevel=0.06, seg=2)
                    wall_box(p, "Trim", face, m, zb - 0.48, c - a, 0.1, 0.2, surf + side * 0.05, bevel=0.03, seg=2)


def room_segments(floor, face, u0, u1, inward, depth=0.6):
    """Split u0..u1 by which room lies `depth` in front of the wall on the `inward` side."""
    axis, plane, _ = face
    segs = []
    u = u0
    step = 0.25
    while u < u1 - 1e-6:
        nu = min(u + step, u1)
        m = (u + nu) / 2
        pt = (m, plane + inward * depth) if axis == "y" else (plane + inward * depth, m)
        mat = paint_at(floor, pt[0], pt[1])
        if segs and segs[-1][2] == mat:
            segs[-1][1] = nu
        else:
            segs.append([u, nu, mat])
        u = nu
    return segs


def rng(seed):
    return random.Random(seed)
