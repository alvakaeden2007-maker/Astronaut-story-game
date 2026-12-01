"""
Build one human character from the MakeHuman base: solved body proportions, R15 skeleton with
skin weights, clothes shaped from the body, short hair, brows, lashes and eyes.

Everything is in metres here (Z up, facing -Y, feet on z=0); the export converts to studs.
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils import noise as mnoise

from . import mhbase as M

# --------------------------------------------------------------------------------------------
# 1. body proportions
# --------------------------------------------------------------------------------------------
DENSITY = 1000.0  # kg/m^3 (lean body tissue with lungs ~ water)


def _body_tris(base):
    tri = []
    for f in base.groups["body"]:
        idx = [i for i, _ in f]
        for k in range(1, len(idx) - 1):
            tri.append((idx[0], idx[k], idx[k + 1]))
    return np.array(tri)


def measure(base, v, tri=None, body_idx=None):
    w = M.to_blender(v)
    J = M.joints(base, w)
    g = J["ground"][2]
    if body_idx is None:
        body_idx = sorted({i for f in base.groups["body"] for i, _ in f})
    if tri is None:
        tri = _body_tris(base)
    top = w[body_idx][:, 2].max() - g
    a, b, c = w[tri[:, 0]], w[tri[:, 1]], w[tri[:, 2]]
    vol = abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)
    return top, vol * DENSITY


# Face and body detail modifiers (MakeHuman targets, weight 0..1): an athletic V-taper with a
# defined chest, shoulders and arms; a square jaw, prominent chin, high cheekbones, a straighter,
# narrower nose, fuller lips, slightly lower brows and hooded eyes.
DETAILS = {
    # body: lean boxer - broad shoulders and chest, tight waist, defined arms
    "torso_torso-vshape-incr": 0.5, "torso_torso-muscle-dorsi-incr": 0.35, "torso_torso-muscle-pectoral-incr": 0.5,
    "stomach_stomach-tone-incr": 0.8, "hip_hip-scale-horiz-decr": 0.12, "buttocks_buttocks-volume-incr": 0.1,
    "neck_neck-scale-horiz-incr": 0.35, "neck_neck-scale-depth-incr": 0.2, "neck_neck-scale-vert-incr": 0.1,
    "armslegs_l-upperarm-muscle-incr": 0.5, "armslegs_r-upperarm-muscle-incr": 0.5,
    "armslegs_l-upperarm-shoulder-muscle-incr": 0.45, "armslegs_r-upperarm-shoulder-muscle-incr": 0.45,
    "armslegs_l-lowerarm-muscle-incr": 0.45, "armslegs_r-lowerarm-muscle-incr": 0.45,
    "armslegs_l-upperleg-muscle-incr": 0.35, "armslegs_r-upperleg-muscle-incr": 0.35,
    "armslegs_l-lowerleg-muscle-incr": 0.4, "armslegs_r-lowerleg-muscle-incr": 0.4,
    "armslegs_l-hand-scale-decr": 0.04, "armslegs_r-hand-scale-decr": 0.04,
    # face: Nordic boxer archetype - long angular face, very high cheekbones and hollow cheeks,
    # heavy forward brow over deep-set eyes, straight narrow nose, thin lips, strong square chin
    "head_head-rectangular": 0.35, "head_head-scale-vert-incr": 0.22, "forehead_forehead-trans-forward": 0.3,
    "forehead_forehead-temple-decr": 0.2, "eyebrows_eyebrows-trans-forward": 0.45, "eyebrows_eyebrows-trans-down": 0.35,
    "eyebrows_eyebrows-angle-down": 0.2,
    "eyes_l-eye-push1-in": 0.35, "eyes_r-eye-push1-in": 0.35, "eyes_l-eye-push2-in": 0.25, "eyes_r-eye-push2-in": 0.25,
    "eyes_l-eye-height1-decr": 0.2, "eyes_r-eye-height1-decr": 0.2, "eyes_l-eye-height2-decr": 0.35,
    "eyes_r-eye-height2-decr": 0.35, "eyes_l-eye-eyefold-down": 0.25, "eyes_r-eye-eyefold-down": 0.25,
    "eyes_l-eye-bag-decr": 0.3, "eyes_r-eye-bag-decr": 0.3,
    "cheek_l-cheek-bones-incr": 0.7, "cheek_r-cheek-bones-incr": 0.7, "cheek_l-cheek-volume-decr": 0.45,
    "cheek_r-cheek-volume-decr": 0.45, "cheek_l-cheek-inner-decr": 0.3, "cheek_r-cheek-inner-decr": 0.3,
    "nose_nose-scale-horiz-decr": 0.25, "nose_nose-point-width-decr": 0.35, "nose_nose-nostrils-width-decr": 0.2,
    "nose_nose-scale-vert-incr": 0.2, "nose_nose-hump-decr": 0.3,
    "mouth_mouth-upperlip-volume-decr": 0.25, "mouth_mouth-lowerlip-volume-decr": 0.15,
    "chin_chin-prominent-incr": 0.45, "chin_chin-width-incr": 0.35, "chin_chin-bones-incr": 0.55,
    "chin_chin-cleft-incr": 0.25,
}


def solve(base, height_m, mass_kg, muscle=1.0, proportions=0.78, log=print, details=None):
    details = DETAILS if details is None else details
    tri = _body_tris(base)
    body_idx = sorted({i for f in base.groups["body"] for i, _ in f})
    h, wt = 0.57, 0.5
    for it in range(10):
        v = M.macro(base, muscle=muscle, weight=wt, height=h, proportions=proportions, details=details)
        hh, kg = measure(base, v, tri, body_idx)
        if abs(hh - height_m) < 0.0005 and abs(kg - mass_kg) < 0.05:
            break
        v2 = M.macro(base, muscle=muscle, weight=wt, height=h + 0.02, proportions=proportions, details=details)
        hh2, kg2 = measure(base, v2, tri, body_idx)
        v3 = M.macro(base, muscle=muscle, weight=wt + 0.02, height=h, proportions=proportions, details=details)
        hh3, kg3 = measure(base, v3, tri, body_idx)
        # 2x2 Newton step on (height, mass)
        jac = np.array([[(hh2 - hh) / 0.02, (hh3 - hh) / 0.02], [(kg2 - kg) / 0.02, (kg3 - kg) / 0.02]])
        step = np.linalg.solve(jac, np.array([height_m - hh, mass_kg - kg]))
        h = float(np.clip(h + step[0], 0.0, 1.0))
        wt = float(np.clip(wt + step[1], 0.0, 1.0))
    v = M.macro(base, muscle=muscle, weight=wt, height=h, proportions=proportions, details=details)
    hh, kg = measure(base, v, tri, body_idx)
    log(f"[char] sliders: muscle {muscle:.2f} weight {wt:.3f} height {h:.3f} proportions {proportions:.2f} "
        f"-> {hh:.3f} m ({hh / 0.3048:.2f} ft), {kg:.1f} kg ({kg / 0.4536:.0f} lb)")
    return v, dict(muscle=muscle, weight=wt, height=h, proportions=proportions, height_m=hh, mass_kg=kg)


# --------------------------------------------------------------------------------------------
# 2. geometry helpers
# --------------------------------------------------------------------------------------------
def mesh_object(name, coll, verts, faces, uvs=None, mats=(), face_mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in verts], [], [list(f) for f in faces])
    me.update()
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        flat = [uv for f in uvs for uv in f]
        layer.data.foreach_set("uv", [c for uv in flat for c in uv])
    for m in mats:
        me.materials.append(m)
    if face_mat is not None:
        me.polygons.foreach_set("material_index", face_mat)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def vertex_normals(verts, faces):
    n = np.zeros_like(verts)
    for f in faces:
        p = verts[f]
        fn = np.zeros(3)
        for k in range(len(f)):  # Newell
            a, b = p[k], p[(k + 1) % len(f)]
            fn += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
        n[f] += fn
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1
    return n / ln[:, None]


def smooth_shell(verts, faces, keep, iters=4, lam=0.5):
    """Laplacian smoothing of a shell (verts not in `keep` move)."""
    nb = [set() for _ in range(len(verts))]
    for f in faces:
        for k in range(len(f)):
            nb[f[k]].add(f[(k + 1) % len(f)])
            nb[f[k]].add(f[k - 1])
    v = verts.copy()
    for _ in range(iters):
        nv = v.copy()
        for i, ns in enumerate(nb):
            if ns and i not in keep:
                nv[i] = v[i] + lam * (v[list(ns)].mean(axis=0) - v[i])
        v = nv
    return v


def smooth_boundary(verts, faces, iters=10, lam=0.5, xy_ok=None):
    """Smooth each open edge loop along itself (clean hems and necklines)."""
    count = {}
    for f in faces:
        for k in range(len(f)):
            e = tuple(sorted((f[k], f[(k + 1) % len(f)])))
            count[e] = count.get(e, 0) + 1
    nb = {}
    for (a, b), cnt in count.items():
        if cnt == 1:
            nb.setdefault(a, []).append(b)
            nb.setdefault(b, []).append(a)
    v = verts.copy()
    for _ in range(iters):
        nv = v.copy()
        for i, ns in nb.items():
            if len(ns) == 2:  # height only: smoothing x/y would shrink the opening into the body
                nv[i][2] = v[i][2] + lam * ((v[ns[0]][2] + v[ns[1]][2]) / 2 - v[i][2])
                if xy_ok is not None and xy_ok(i):  # open vertical edges (shirt fronts) also smooth sideways
                    nv[i][0] = v[i][0] + lam * ((v[ns[0]][0] + v[ns[1]][0]) / 2 - v[i][0])
        v = nv
    return v


def edge_distance(verts, faces, seeds):
    """Distance along the mesh edges from a set of vertices (Dijkstra)."""
    import heapq
    nb = [set() for _ in range(len(verts))]
    for f in faces:
        for k in range(len(f)):
            nb[f[k]].add(f[(k + 1) % len(f)])
            nb[f[k]].add(f[k - 1])
    dist = np.full(len(verts), np.inf)
    heap = [(0.0, s) for s in seeds]
    for s in seeds:
        dist[s] = 0.0
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for j in nb[i]:
            nd = d + float(np.linalg.norm(verts[i] - verts[j]))
            if nd < dist[j]:
                dist[j] = nd
                heapq.heappush(heap, (nd, j))
    return dist


def boundary_verts(faces):
    count = {}
    for f in faces:
        for k in range(len(f)):
            e = tuple(sorted((f[k], f[(k + 1) % len(f)])))
            count[e] = count.get(e, 0) + 1
    out = set()
    for (a, b), c in count.items():
        if c == 1:
            out |= {a, b}
    return out


def submesh(faces, keep_vert):
    """Faces whose every vertex passes keep_vert; returns (faces in new indexing, old index list)."""
    sel = [f for f in faces if all(keep_vert[i] for i in f)]
    used = sorted({i for f in sel for i in f})
    remap = {o: n for n, o in enumerate(used)}
    return [[remap[i] for i in f] for f in sel], np.array(used), sel


# --------------------------------------------------------------------------------------------
# 3. regions
# --------------------------------------------------------------------------------------------
SEGMENTS = {  # label: (joint a, joint b, radius scale)
    "head": ("head", "head-2", 0.10), "neck": ("neck", "head", 0.055),
    "torso": ("pelvis", "neck", 0.15),
    "l_uarm": ("l-shoulder", "l-elbow", 0.05), "r_uarm": ("r-shoulder", "r-elbow", 0.05),
    "l_farm": ("l-elbow", "l-hand", 0.04), "r_farm": ("r-elbow", "r-hand", 0.04),
    "l_hand": ("l-hand", "l-finger-3-4", 0.035), "r_hand": ("r-hand", "r-finger-3-4", 0.035),
    "l_thigh": ("l-upper-leg", "l-knee", 0.08), "r_thigh": ("r-upper-leg", "r-knee", 0.08),
    "l_shin": ("l-knee", "l-ankle", 0.055), "r_shin": ("r-knee", "r-ankle", 0.055),
    "l_foot": ("l-ankle", "l-foot-2", 0.04), "r_foot": ("r-ankle", "r-foot-2", 0.04),
}


def seg_param(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return t, np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def label(verts, J):
    names = list(SEGMENTS)
    d = np.zeros((len(verts), len(names)))
    ts = {}
    for k, n in enumerate(names):
        a, b, r = SEGMENTS[n]
        t, dist = seg_param(verts, J[a], J[b])
        d[:, k] = dist / r
        ts[n] = t
    lab = np.array(names)[d.argmin(axis=1)]
    return lab, ts


# --------------------------------------------------------------------------------------------
# 4. the character
# --------------------------------------------------------------------------------------------
class Character:
    pass


def build(coll, mats, height_m=1.854, mass_kg=72.6, log=print, sole=0.028, text="GROW A\nDISASTER"):
    base = M.load()
    v, info = solve(base, height_m, mass_kg, log=log)
    W = M.to_blender(v)
    J0 = M.joints(base, W)
    ground = J0["ground"][2]
    W = W - np.array([0, 0, ground - sole])  # stand on sneaker soles
    J = {k: p - np.array([0, 0, ground - sole]) for k, p in J0.items()}
    _mouth_from_teeth(base, W, J)

    c = Character()
    c.info, c.J, c.objects, c.text = info, J, {}, text
    # body
    bfaces = base.groups["body"]
    used = sorted({i for f in bfaces for i, _ in f})
    remap = {o: n for n, o in enumerate(used)}
    bv = W[used]
    bf = [[remap[i] for i, _ in f] for f in bfaces]
    buv = [[tuple(base.uvs[t]) for _, t in f] for f in bfaces]
    nrm = vertex_normals(bv, bf)
    lab, ts = label(bv, J)
    c.body_v, c.body_f, c.lab = bv, bf, lab

    body = mesh_object("Body", coll, bv, bf, buv, [mats["Skin"]])
    _skin_tint(body, bv, nrm, lab, J)
    cover, top, side, _ = hair_fields(bv, nrm, lab, J)
    scalp = np.zeros((len(bv), 4))
    scalp[:, 0] = cover * side  # how dense the buzzed hair is (the fade)
    scalp[:, 1] = top
    scalp[:, 3] = 1
    sa = body.data.color_attributes.new("scalp", "FLOAT_COLOR", "POINT")
    sa.data.foreach_set("color", scalp.ravel())
    c.hair_side = (cover * (1 - top), cover * side)
    c.objects["Body"] = body

    # clothes (shells of the body surface, so they follow it exactly and share its weights)
    c.sources = {}
    shirt_hem = J["pelvis"][2] + 0.0
    waist = J["pelvis"][2] + 0.075
    neck_z = J["neck"][2]
    ankle_z = J["l-ankle"][2]

    def front(i):
        return max(0.0, -nrm[i][1])

    is_arm_u = {"l_uarm", "r_uarm"}
    clav = (J["l-clavicle"][2] + J["r-clavicle"][2]) / 2

    def neckline(i):  # crew neck: dips ~2 cm at the front, sits up the neck at the sides/back
        p = bv[i]
        fr = max(0.0, -(p[1] - J["neck"][1]) / 0.06)
        return clav + 0.075 - 0.045 * min(1.0, fr) ** 1.5

    shirt_keep = np.array([
        (lab[i] in ("torso", "neck") and shirt_hem <= bv[i][2] <= neckline(i) + 0.03)
        or (lab[i] in is_arm_u and ts[lab[i]][i] <= 0.5)
        for i in range(len(bv))])
    neck_ok = np.array([bv[i][2] <= neckline(i) for i in range(len(bv))])
    jeans_keep = np.array([
        (lab[i] == "torso" and bv[i][2] <= waist)
        or (lab[i] in ("l_thigh", "r_thigh", "l_shin", "r_shin") and bv[i][2] >= ankle_z + 0.035)
        for i in range(len(bv))])
    shoe_keep = np.array([
        (lab[i] in ("l_foot", "r_foot")) or (lab[i] in ("l_shin", "r_shin") and bv[i][2] <= ankle_z + 0.045)
        for i in range(len(bv))])
    belt_keep = np.array([lab[i] == "torso" and waist - 0.042 <= bv[i][2] <= waist + 0.002 for i in range(len(bv))])

    def offset_shirt(i, p):
        z = bv[i][2]
        if lab[i] in is_arm_u:
            return 0.011 + 0.01 * ts[lab[i]][i]
        loose = np.clip((J["spine-2"][2] - z) / (J["spine-2"][2] - shirt_hem), 0, 1)
        return 0.006 + 0.012 * loose * loose + 0.004 * max(0.0, nrm[i][2] * -1)

    def offset_jeans(i, p):
        z = bv[i][2]
        if lab[i] == "torso":
            return 0.006
        kz = J["l-knee"][2]
        if z > kz:
            return 0.009 + 0.012 * (1 - (z - kz) / (waist - kz))
        return 0.021 + 0.016 * (1 - (z - ankle_z) / (kz - ankle_z))

    def offset_shoe(i, p):
        return 0.010

    def shirt_folds(i, p):
        if lab[i] in is_arm_u:  # rings around the sleeve
            t = ts[lab[i]][i]
            return 0.0018 * math.sin(t * 55 + 3 * mnoise.noise(Vector(p * 30))) * (0.4 + t)
        loose = np.clip((J["spine-2"][2] - p[2]) / (J["spine-2"][2] - shirt_hem), 0, 1)
        drape = mnoise.noise(Vector((p[0] * 55, p[1] * 55, p[2] * 7)))  # vertical drape lines
        pull = mnoise.noise(Vector(((p[0] + p[2]) * 30, p[1] * 30, (p[2] - abs(p[0])) * 30)))  # armpit pulls
        return 0.0035 * drape * loose + 0.0012 * pull

    shirt = _shell("Tshirt", coll, bv, bf, buv, nrm, shirt_keep, offset_shirt, mats["Cotton"], wrinkle=0.0012,
                   smooth=3, thick=0.0022, hem_flare=0.003, any_ok=neck_ok, clamp_z=neckline, folds=shirt_folds,
                   band=(0.016, mats["Rib"], 0.0012))
    def jean_folds(i, p):
        z = p[2]
        kz = J["l-knee"][2]
        f = 0.0
        if z < ankle_z + 0.13:  # stacking above the shoe
            f += 0.0045 * (1 - (z - ankle_z) / 0.13) * math.sin(z * 330 + 4 * mnoise.noise(Vector(p * 25)))
        if abs(z - kz) < 0.07:  # knee creases
            f += 0.0022 * (1 - abs(z - kz) / 0.07) * math.sin(z * 260 + 3 * mnoise.noise(Vector(p * 20)))
        if waist - 0.2 < z < waist - 0.08 and p[1] < 0:  # crotch whiskers
            f += 0.0012 * math.sin((z + abs(p[0]) * 1.6) * 300)
        return f

    rk = J["r-knee"]
    rip = np.array([lab[i] in ("r_thigh", "r_shin") and bv[i][1] < rk[1] - 0.025
                    and ((bv[i][0] - rk[0]) / 0.032) ** 2 + ((bv[i][2] - rk[2] - 0.01) / 0.022) ** 2 < 1
                    for i in range(len(bv))])
    jeans = _shell("Jeans", coll, bv, bf, buv, nrm, jeans_keep & ~rip, offset_jeans, mats["Denim"], wrinkle=0.0015,
                   smooth=2, thick=0.003, hem_flare=0.003, folds=jean_folds, band=(0.03, mats["DenimBand"], 0.0015),
                   band_filter=lambda i: bv[i][2] > waist - 0.05 or bv[i][2] < ankle_z + 0.08)
    c.objects["RipThreads"] = _rip_threads(coll, mats, bv, nrm, rip, rk)
    over = _overshirt(coll, mats, bv, bf, buv, nrm, lab, ts, J, shirt_hem, neckline)
    c.objects[over.name] = over
    c.sources[over.name] = over["src"]
    c.objects["Buttons"] = _buttons(coll, mats, over, J)
    c.objects["ShirtPrint"] = _print(coll, mats, shirt, J, c.text)
    c.objects.update(_accessories(coll, mats, bv, nrm, lab, J, clav))
    pocket_keep = np.array([lab[i] in ("torso", "l_thigh", "r_thigh") and bv[i][1] > 0.03
                            and 0.028 < abs(bv[i][0]) < 0.14
                            and waist - 0.235 + 0.04 * abs((abs(bv[i][0]) - 0.084) / 0.056) < bv[i][2] < waist - 0.05
                            for i in range(len(bv))])
    pockets = _shell("BackPockets", coll, bv, bf, buv, nrm, pocket_keep, lambda i, p: offset_jeans(i, p) + 0.0045,
                     mats["Denim"],
                     wrinkle=0.0, smooth=1, thick=0.002, band=(0.006, mats["DenimBand"], 0.0004))
    c.objects[pockets.name] = pockets
    c.sources[pockets.name] = pockets["src"]
    for ob in (shirt, jeans):
        c.objects[ob.name] = ob
        c.sources[ob.name] = ob["src"]
    c.objects.update(_sneakers(coll, mats, bv, lab, J, sole))
    _ = (belt_keep, shoe_keep, offset_shoe)

    # head parts: eyes, hair, brows, lashes
    c.objects.update(_eyes(coll, mats, base, v, ground - sole))
    hair = _hair_cap(coll, mats, bv, bf, nrm, lab, J)
    c.objects["Hair"] = hair
    brows = _brows(coll, mats, bv, bf, nrm, J)
    c.objects["Eyebrows"] = brows
    lashes = _lashes(coll, mats, base, W)
    c.objects["Eyelashes"] = lashes
    return c


def _shell(name, coll, bv, bf, buv, nrm, keep, offset, mat, wrinkle=0.002, smooth=2, thick=0.002, hem_flare=0.0,
           sole=None, keep_bottom=False, any_ok=None, clamp_z=None, band=None, folds=None, band_filter=None,
           edge_xy=None):
    if any_ok is not None:  # faces straddling a cut line are kept, their outer corners snapped onto it
        bf_ok = [f for f in bf if all(keep[i] for i in f) and any(any_ok[i] for i in f)]
        keep2 = np.zeros(len(keep), bool)
        for f in bf_ok:
            keep2[f] = True
        faces, src, sel = submesh(bf_ok, keep2)
    else:
        faces, src, sel = submesh(bf, keep)
    idx_of = {tuple(f): k for k, f in enumerate(bf)}
    uv = [buv[idx_of[tuple(f)]] for f in sel]
    pv = bv[src].copy()
    bnd = boundary_verts(faces)
    for k, i in enumerate(src):
        d = offset(i, pv[k])
        if k in bnd:
            d += hem_flare
        n = nrm[i]
        if wrinkle:
            p = Vector(bv[i] * 40.0)
            d += wrinkle * (mnoise.noise(p) * 0.6 + mnoise.noise(Vector((p.x * 0.4, p.y * 0.4, p.z * 3.0))) * 0.6)
        if folds is not None:
            d += folds(i, bv[i])
        pv[k] = bv[i] + n * d
        if clamp_z is not None and any_ok is not None and not any_ok[i]:
            pv[k][2] = min(pv[k][2], clamp_z(i) + 0.004)
    keep_set = set(bnd) if not keep_bottom else set()
    pv = smooth_shell(pv, faces, keep_set, iters=smooth, lam=0.45)
    pv = smooth_boundary(pv, faces, iters=12,
                         xy_ok=None if edge_xy is None else (lambda k: edge_xy(src[k])))
    if edge_xy is not None:
        pv = smooth_boundary(pv, faces, iters=25, lam=0.5, xy_ok=lambda k: edge_xy(src[k]))
    mats = [mat]
    face_mat = None
    if band:  # hems / collar / waistband: a strip along every open edge, raised and in its own material
        width, band_mat, lift = band
        seeds = [k for k in bnd if band_filter is None or band_filter(src[k])]
        dist = edge_distance(pv, faces, seeds)
        nrm_s = vertex_normals(pv, faces)
        for k in range(len(pv)):
            if dist[k] < width:
                pv[k] = pv[k] + nrm_s[k] * lift * (1 - 0.3 * dist[k] / width)
        mats = [mat, band_mat]
        face_mat = [1 if all(dist[i] < width for i in f) else 0 for f in faces]
    if sole:
        s, sole_mat = sole
        for k, i in enumerate(src):
            if bv[i][2] < s + 0.016:  # the underside of the foot becomes a flat sole
                pv[k][2] = min(pv[k][2], 0.0) if bv[i][2] < s + 0.006 else pv[k][2]
                if bv[i][2] < s + 0.006:
                    pv[k][2] = 0.0
                else:
                    pv[k][2] = min(pv[k][2], 0.012)
        mats = [mat, sole_mat]
        face_mat = [1 if all(pv[i][2] < 0.03 for i in f) else 0 for f in faces]
    ob = mesh_object(name, coll, pv, faces, uv, mats, face_mat)
    if thick:
        mod = ob.modifiers.new("Thickness", "SOLIDIFY")
        mod.thickness = thick
        mod.offset = 1.0
        mod.use_rim = True
    ob["src"] = [int(i) for i in src]
    return ob


def _buckle(coll, mats, belt, J, z, c):
    y = min(v.co.y for v in belt.data.vertices if abs(v.co.x) < 0.01) - 0.004
    bm = bmesh.new()
    for (sx, sz, sy, cx) in ((0.05, 0.038, 0.006, 0.0),):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, y - sy / 2, z)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0025, segments=2, affect="EDGES")
    me = bpy.data.meshes.new("BeltBuckle")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["Metal"])
    ob = bpy.data.objects.new("BeltBuckle", me)
    coll.objects.link(ob)
    c.objects["BeltBuckle"] = ob


def _laces(coll, mats, shoes, J, c):
    bm = bmesh.new()
    pts = np.array([v.co[:] for v in shoes.data.vertices])
    for side in ("l", "r"):
        a, b = J[f"{side}-ankle"], J[f"{side}-foot-1"]
        for k in range(5):
            t = 0.25 + 0.14 * k
            p = a + (b - a) * t
            near = pts[(np.abs(pts[:, 0] - p[0]) < 0.02) & (np.abs(pts[:, 1] - p[1]) < 0.008)]
            if not len(near):
                continue
            top = near[:, 2].max() + 0.002
            for dx in (-0.016, 0.016):
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((p[0] + dx, p[1], top - 0.002))
                                      @ Matrix.Diagonal((0.006, 0.006, 0.004, 1)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((p[0], p[1], top))
                                  @ Matrix.Diagonal((0.034, 0.005, 0.003, 1)))
    me = bpy.data.meshes.new("Laces")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["Laces"])
    ob = bpy.data.objects.new("Laces", me)
    coll.objects.link(ob)
    c.objects["Laces"] = ob


def _eyes(coll, mats, base, v, zshift):
    pv, faces = M.fit_proxy(M.os.path.join(M.HERE, "eyes", "high-poly.mhclo"), v)
    W = M.to_blender(pv) - np.array([0, 0, zshift])
    # split into the 4 shells: per eye, the slightly deeper one is the cornea
    nb = {}
    for f in faces:
        for a in f:
            nb.setdefault(a, set()).update(f)
    seen, comps = set(), []
    for s in range(len(W)):
        if s in seen:
            continue
        st, comp = [s], []
        seen.add(s)
        while st:
            x = st.pop()
            comp.append(x)
            for y in nb[x]:
                if y not in seen:
                    seen.add(y)
                    st.append(y)
        comps.append(comp)
    out = {}
    for side in (1, -1):
        cs = [cp for cp in comps if np.sign(W[cp][:, 0].mean()) == side]
        cs.sort(key=lambda cp: np.ptp(W[cp][:, 1]))
        ball, cornea = cs[0], cs[1]
        for part, comp in (("Eyeball", ball), ("Cornea", cornea)):
            cset = set(comp)
            fs = [f for f in faces if f[0] in cset]
            used = sorted(cset)
            rm = {o: n for n, o in enumerate(used)}
            pts = W[used]
            fl = [[rm[i] for i in f] for f in fs]
            name = f"{part}_{'L' if side > 0 else 'R'}"
            if part == "Eyeball":
                cen = (pts.min(axis=0) + pts.max(axis=0)) / 2
                fm = []
                for f in fl:
                    d = pts[f].mean(axis=0) - cen
                    ang = math.degrees(math.acos(max(-1, min(1, -d[1] / (np.linalg.norm(d) + 1e-9)))))
                    fm.append(2 if ang < 7.5 else (1 if ang < 26 else 0))
                ob = mesh_object(name, coll, pts, fl, None, [mats["Sclera"], mats["Iris"], mats["Pupil"]], fm)
                ob["eye_centre"] = list(map(float, cen))
                rr = np.zeros((len(pts), 4))
                rr[:, 3] = 1
                for k2, p2 in enumerate(pts):
                    d = p2 - cen
                    rr[k2, 0] = math.degrees(math.acos(max(-1, min(1, -d[1] / (np.linalg.norm(d) + 1e-9))))) / 26.0
                    rr[k2, 1] = (math.atan2(d[2], d[0]) / (2 * math.pi)) % 1.0
                at = ob.data.color_attributes.new("iris", "FLOAT_COLOR", "POINT")
                at.data.foreach_set("color", rr.ravel())
            else:
                ob = mesh_object(name, coll, pts, fl, None, [mats["Cornea"]])
            out[name] = ob
    return out


def _mouth_from_teeth(base, W, J):
    """The lip line sits between the upper and lower teeth helpers (MakeHuman's 'mouth' joint
    marker is ~2.5 cm higher, under the nose)."""
    pts = []
    for g in ("helper-upper-teeth", "helper-lower-teeth"):
        idx = sorted({i for f in base.groups[g] for i, _ in f})
        pts.append(W[idx].mean(axis=0))
    J["mouth"] = (pts[0] + pts[1]) / 2


def hairline(J, p, centre):
    """Height of the hairline, by angle around the head (0 = forehead, 90 = over the ear,
    180 = nape): a natural front line with slight temple recession, short sideburns in front of
    the ears, round the top of the ears, low at the nape."""
    eye_z = J["l-eye"][2]
    mouth_z = J["mouth"][2]
    ang = math.degrees(math.atan2(abs(p[0] - centre[0]), -(p[1] - centre[1])))
    pts = [(0, eye_z + 0.060), (18, eye_z + 0.064), (34, eye_z + 0.056), (50, eye_z + 0.042), (64, eye_z + 0.03),
           (72, eye_z + 0.012), (77, eye_z - 0.024), (84, eye_z - 0.026), (89, eye_z + 0.006), (100, eye_z + 0.014),
           (118, eye_z + 0.004), (140, mouth_z + 0.0), (180, mouth_z - 0.03)]
    for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
        if a0 <= ang <= a1:
            return z0 + (z1 - z0) * (ang - a0) / (a1 - a0)
    return pts[-1][1]


def _smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def hair_fields(bv, nrm, lab, J):
    """Per body vertex: coverage (0 bare .. 1 full), 'top' (1 = the longer top section) and the
    side length factor of a low taper fade (short near the ears and nape, ~1 cm higher up)."""
    head = (lab == "head") | (lab == "neck")
    hv = bv[lab == "head"]
    centre = np.array([0.0, hv[:, 1].mean(), 0.0])
    eye_z = J["l-eye"][2]
    n = len(bv)
    cover, top, side = np.zeros(n), np.zeros(n), np.zeros(n)
    for i in np.nonzero(head)[0]:
        p = bv[i]
        hz = hairline(J, p, centre)
        cover[i] = _smooth(hz - 0.004, hz + 0.016, p[2])
        ang = math.degrees(math.atan2(abs(p[0]), -(p[1] - centre[1])))
        # the top section runs from the front hairline over the crown; the sides start below the
        # parietal ridge (where the normals stop facing up) and at the temples
        ridge = _smooth(0.22, 0.5, nrm[i][2])
        front = 1.0 - _smooth(38.0, 58.0, ang)
        top[i] = max(ridge, front) * cover[i]
        side[i] = 0.5 + 0.5 * _smooth(hz, hz + 0.02, p[2])  # high and tight: short, tapering at the edges
    return cover, top, side, centre


def _hair_cap(coll, mats, bv, bf, nrm, lab, J):
    """The top section as a thin shell whose edge dissolves (alpha) into the faded sides."""
    cover, top, side, centre = hair_fields(bv, nrm, lab, J)
    keep = top > 0.05
    faces, src, _ = submesh(bf, keep)
    pv = bv[src].copy()
    hmax = bv[src][:, 2].max()
    hmin = bv[src][:, 2].min()
    for k, i in enumerate(src):
        pv[k] = bv[i] + nrm[i] * (0.0005 + 0.0035 * top[i] ** 2)
    pv = smooth_shell(pv, faces, boundary_verts(faces), iters=2)
    ob = mesh_object("Hair", coll, pv, faces, None, [mats["HairCap"]])
    fade = np.zeros((len(pv), 4))
    fade[:, 0] = [top[i] ** 1.6 for i in src]
    fade[:, 3] = 1
    attr = ob.data.color_attributes.new("fade", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", fade.ravel())
    ob["src"] = [int(i) for i in src]
    ob["hair_z"] = [float(hmin), float(hmax)]
    return ob


def _surface_at(kd, bv, nrm, x, z, near_y):
    """Front-facing body surface point closest to (x, ., z)."""
    best = None
    for co, i, d in kd.find_n((x, near_y, z), 12):
        if nrm[i][1] < -0.2 and (best is None or d < best[1]):
            best = (i, d)
    i = best[0] if best else kd.find((x, near_y, z))[1]
    return bv[i], nrm[i]


def _brows(coll, mats, bv, bf, nrm, J):
    """Each brow is a tapered ribbon laid along the brow ridge (thick at the inner end, thin at the tail)."""
    from mathutils import kdtree
    kd = kdtree.KDTree(len(bv))
    for i, p in enumerate(bv):
        kd.insert(p, i)
    kd.balance()
    verts, faces = [], []
    n = 16
    for side in ("l", "r"):
        e = J[f"{side}-eye"]
        sx = np.sign(e[0])
        base = len(verts)
        for k in range(n + 1):
            t = k / n
            dx = -0.021 + 0.054 * t
            x = e[0] + sx * dx
            zc = e[2] + 0.0185 + 0.0045 * math.sin(math.pi * min(1.0, t * 1.25)) - 0.004 * max(0.0, t - 0.75) / 0.25
            half = 0.0042 * (1 - t) + 0.0012 * t
            for dz in (-half * 0.8, half):
                p, nn = _surface_at(kd, bv, nrm, x, zc + dz, e[1] - 0.03)
                q = np.array([x, p[1], zc + dz]) + nn * 0.0012
                verts.append(q)
        for k in range(n):
            a = base + 2 * k
            faces.append([a, a + 2, a + 3, a + 1] if sx > 0 else [a, a + 1, a + 3, a + 2])
    ob = mesh_object("Eyebrows", coll, np.array(verts), faces, None, [mats["Brow"]])
    return ob


def _lashes(coll, mats, base, W):
    """Upper lashes only (the helper's lower row reads as eyeliner at game distance)."""
    out_f = []
    for side in ("l", "r"):
        groups = [(g, f) for g, f in base.groups.items() if g.startswith(f"helper-{side}-eyelashes")]
        best = None
        for g, f in groups:
            idx = sorted({i for x in f for i, _ in x})
            z = W[idx][:, 2].mean()
            if best is None or z > best[0]:
                best = (z, f)
        out_f += [[i for i, _ in x] for x in best[1]]
    used = sorted({i for f in out_f for i in f})
    rm = {o: n for n, o in enumerate(used)}
    return mesh_object("Eyelashes", coll, W[used], [[rm[i] for i in f] for f in out_f], None, [mats["Lash"]])


def _mouth(coll, mats, bv, lab, J):
    """Dark mouth interior just behind the lips, so the lip seam reads as a shadowed line."""
    m = J["mouth"]
    hv = bv[lab == "head"]
    near = hv[(np.abs(hv[:, 0]) < 0.006) & (np.abs(hv[:, 2] - m[2]) < 0.004)]
    front = near[:, 1].min() if len(near) else m[1] - 0.05
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0,
                              matrix=Matrix.Translation((0.0, front + 0.011, m[2])) @ Matrix.Diagonal((0.029, 0.014, 0.0095, 1)))
    me = bpy.data.meshes.new("Mouth")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["MouthInside"])
    ob = bpy.data.objects.new("Mouth", me)
    coll.objects.link(ob)
    return ob


def _sneakers(coll, mats, bv, lab, J, sole):
    """Lofted sneakers around each foot: rounded upper, toe box, collar, cupsole with toe spring,
    heel tab and laces over the instep."""
    out = {}
    for side in ("l", "r"):
        a = J[f"{side}-ankle"]
        tip = J[f"{side}-foot-2"]
        fwd = np.array([tip[0] - a[0], tip[1] - a[1], 0.0])
        fwd /= np.linalg.norm(fwd)
        lat = np.array([-fwd[1], fwd[0], 0.0])
        sel = (lab == f"{side}_foot") | ((lab == f"{side}_shin") & (bv[:, 2] < a[2] + 0.02))
        pts = bv[sel]
        s = (pts - a) @ fwd
        l_ = (pts - a) @ lat
        s0, s1 = s.min() - 0.012, s.max() + 0.016
        mid = (l_.max() + l_.min()) / 2
        n, m = 22, 24
        rows = []
        for k in range(n + 1):
            t = k / n
            st = s0 + (s1 - s0) * t
            band = np.abs(s - st) < (s1 - s0) / n * 1.2
            if band.sum() < 3:
                band = np.abs(s - st) < (s1 - s0) / n * 3
            lo, hi = l_[band].min() - mid, l_[band].max() - mid
            hw = (hi - lo) / 2 + 0.013
            lc = mid + (hi + lo) / 2
            top = pts[band][:, 2].max() + 0.009
            if t < 0.38:  # collar rises to just under the ankle bone
                top = max(top, a[2] + 0.012 - 0.03 * t)
            top = min(top, a[2] + 0.02)
            top = max(top, sole + 0.05 - 0.01 * max(0.0, t - 0.85) / 0.15)  # chunky toe box
            end = math.sin(math.pi * min(t, 1 - t) / 0.12 * 0.5) if min(t, 1 - t) < 0.12 else 1.0
            spring = 0.012 * max(0.0, t - 0.82) / 0.18
            zb = sole - 0.004 + spring
            ring = []
            for j in range(m):
                ang = 2 * math.pi * j / m
                cy, sy = math.cos(ang), math.sin(ang)
                ex = 2.6
                ry = abs(cy) ** (2 / ex) * np.sign(cy)
                rz = abs(sy) ** (2 / ex) * np.sign(sy)
                w = hw * max(end, 0.25) * (0.92 if rz > 0 else 1.0)
                zc, hz = (zb + top) / 2, (top - zb) / 2 * max(end, 0.3)
                p = a + fwd * st + lat * (lc + ry * w)
                ring.append((p[0], p[1], zc + rz * hz))
            rows.append(ring)
        verts, faces, mat = [], [], []
        for ring in rows:
            verts += ring
        for k in range(n):
            for j in range(m):
                q = [k * m + j, k * m + (j + 1) % m, (k + 1) * m + (j + 1) % m, (k + 1) * m + j]
                faces.append(q)
                mat.append(0)
        cap0 = len(verts)
        verts.append(tuple(np.mean(rows[0], axis=0)))
        cap1 = len(verts)
        verts.append(tuple(np.mean(rows[-1], axis=0)))
        for j in range(m):
            faces.append([cap0, (j + 1) % m, j])
            faces.append([cap1, n * m + j, n * m + (j + 1) % m])
            mat += [0, 0]
        V = np.array(verts)
        # sole band: everything below the sole line is rubber
        for fi, f in enumerate(faces):
            if V[f][:, 2].mean() < sole + 0.006:
                mat[fi] = 1
        # flatten the bottom
        V[:, 2] = np.where(V[:, 2] < sole - 0.002, np.maximum(0.0, V[:, 2] - (sole - 0.004)) * 0.2, V[:, 2])
        name = f"Sneaker_{'L' if side == 'l' else 'R'}"
        ob = mesh_object(name, coll, V, faces, None, [mats["ShoeUpper"], mats["ShoeSole"]], mat)
        out[name] = ob
        # laces over the instep
        import bmesh as _bm
        bm = _bm.new()
        for k in range(6):
            t = 0.36 + 0.075 * k
            st = s0 + (s1 - s0) * t
            band = np.abs(s - st) < 0.01
            top = (pts[band][:, 2].max() if band.any() else a[2]) + 0.0115
            ctr = a + fwd * st + lat * mid
            mat4 = Matrix.Translation((ctr[0], ctr[1], top)) @ Matrix.Rotation(math.atan2(lat[1], lat[0]), 4, "Z")
            _bm.ops.create_cube(bm, size=1.0, matrix=mat4 @ Matrix.Diagonal((0.04 - 0.002 * k, 0.005, 0.003, 1)))
        me = bpy.data.meshes.new(f"Laces_{side}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats["Laces"])
        lo_ = bpy.data.objects.new(f"Laces_{'L' if side == 'l' else 'R'}", me)
        coll.objects.link(lo_)
        out[lo_.name] = lo_
    return out


def _overshirt(coll, mats, bv, bf, buv, nrm, lab, ts, J, hem, neckline):
    """Open flannel overshirt: loose, longer than the tee, collar, sleeves rolled just below the
    elbow, the front left open."""
    ny = J["neck"][1]
    lo = hem - 0.035

    def opening(i):  # the open front, wider toward the hem
        p = bv[i]
        if p[1] > ny - 0.03:
            return False
        w = 0.075 + 0.04 * min(1.0, max(0.0, (J["spine-1"][2] - p[2]) / (J["spine-1"][2] - lo)))
        return abs(p[0]) < w

    arms_u, arms_f = ("l_uarm", "r_uarm"), ("l_farm", "r_farm")
    keep = np.array([
        not opening(i) and (
            (lab[i] in ("torso", "neck") and lo <= bv[i][2] <= neckline(i) + 0.03)
            or lab[i] in arms_u or (lab[i] in arms_f and ts[lab[i]][i] <= 0.22))
        for i in range(len(bv))])
    collar_ok = np.array([bv[i][2] <= neckline(i) + 0.012 for i in range(len(bv))])
    loose_top = J["spine-1"][2]

    def off(i, p):
        if lab[i] in arms_u or lab[i] in arms_f:
            return 0.014 + 0.005 * (ts[lab[i]][i] if lab[i] in arms_u else 1.0)
        loose = np.clip((loose_top - p[2]) / (loose_top - lo), 0, 1)
        edge = 0.01 if abs(p[0]) < 0.13 and p[1] < ny - 0.03 else 0.0
        return 0.016 + 0.016 * loose + edge * loose

    def folds(i, p):
        if lab[i] in arms_f or (lab[i] in arms_u and ts[lab[i]][i] > 0.7):
            return 0.003 * math.sin(p[2] * 240 + 3 * mnoise.noise(Vector(p * 30)))
        return 0.0045 * mnoise.noise(Vector((p[0] * 40, p[1] * 40, p[2] * 6)))

    ob = _shell("Overshirt", coll, bv, bf, buv, nrm, keep, off, mats["Flannel"], wrinkle=0.0015, smooth=3,
                thick=0.0028, hem_flare=0.004, any_ok=collar_ok, clamp_z=lambda i: neckline(i) + 0.012, folds=folds,
                edge_xy=lambda i: abs(bv[i][0]) < 0.16 and bv[i][1] < ny - 0.02,
                band=(0.03, mats["Flannel"], 0.004))
    return ob


def _buttons(coll, mats, over, J):
    """Buttons down the right front edge (his right), on the placket."""
    pts = np.array([v.co[:] for v in over.data.vertices])
    bm = bmesh.new()
    zs = np.linspace(J["spine-1"][2] + 0.02, J["pelvis"][2] - 0.01, 6)
    for z in zs:
        band = pts[(np.abs(pts[:, 2] - z) < 0.01) & (pts[:, 0] < 0) & (pts[:, 1] < J["neck"][1] - 0.03)]
        if not len(band):
            continue
        p = band[band[:, 0].argmax()]  # the inner edge of the right front panel
        x, y = p[0] - 0.012, p[1] - 0.003
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.0055, radius2=0.005, depth=0.0025,
                              matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    me = bpy.data.meshes.new("Buttons")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["Button"])
    o = bpy.data.objects.new("Buttons", me)
    coll.objects.link(o)
    return o


def _print(coll, mats, shirt, J, text):
    """Screen-printed text on the tee, projected onto the chest so it follows the fabric."""
    from mathutils.bvhtree import BVHTree
    cu = bpy.data.curves.new("PrintText", "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = 0.022
    cu.space_line = 0.95
    cu.resolution_u = 3
    tmp = bpy.data.objects.new("PrintText", cu)
    coll.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    sv = [v.co.copy() for v in shirt.data.vertices]
    tree = BVHTree.FromPolygons(sv, [list(p.vertices) for p in shirt.data.polygons])
    zc = J["spine-1"][2] - 0.045
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True)
    for v in bm.verts:
        x, z = v.co.x, zc + v.co.y
        hit = tree.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
        if hit[0] is not None:
            v.co = hit[0] + hit[1] * 0.0028
        else:
            v.co = Vector((x, -0.2, z))
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(mats["Print"])
    ob = bpy.data.objects.new("ShirtPrint", me)
    coll.objects.link(ob)
    return ob


def _rip_threads(coll, mats, bv, nrm, rip, rk):
    """Frayed white weft threads across the ripped knee."""
    pts = bv[rip]
    bm = bmesh.new()
    if len(pts):
        x0, x1 = pts[:, 0].min(), pts[:, 0].max()
        zs = np.linspace(pts[:, 2].min() + 0.004, pts[:, 2].max() - 0.004, 6)
        for k, z in enumerate(zs):
            row = pts[np.abs(pts[:, 2] - z) < 0.006]
            if not len(row):
                continue
            y = row[:, 1].min() - 0.016
            verts = []
            for t in np.linspace(0, 1, 9):
                x = x0 + (x1 - x0) * t
                sag = 0.003 * math.sin(math.pi * t) + 0.001 * math.sin(t * 17 + k)
                verts.append(Vector((x, y + 0.002 * math.sin(t * 9 + k), z - sag)))
            for a, b in zip(verts, verts[1:]):
                d = b - a
                mat4 = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
                bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.0007, radius2=0.0007,
                                      depth=d.length, matrix=mat4)
    me = bpy.data.meshes.new("RipThreads")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["Thread"])
    ob = bpy.data.objects.new("RipThreads", me)
    coll.objects.link(ob)
    return ob


def _ring_around(bv, centre, axis, radius_pad, n=40):
    """A loop around a limb: the limb's radius around `axis` at `centre`, padded."""
    axis = axis / np.linalg.norm(axis)
    rel = bv - centre
    along = rel @ axis
    near = rel[np.abs(along) < 0.008]
    near = near - np.outer(near @ axis, axis)
    r = np.linalg.norm(near, axis=1).max() if len(near) else 0.03
    u = np.cross(axis, [0, 0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(axis, u)
    return [Vector(centre + (u * math.cos(a) + w * math.sin(a)) * (r + radius_pad))
            for a in np.linspace(0, 2 * math.pi, n + 1)], u, w, r


def _accessories(coll, mats, bv, nrm, lab, J, clav):
    """Watch on the left wrist, cord bracelet on the right, a thin chain at the collar."""
    out = {}

    def tube_obj(name, pts, r, mat, seg=8):
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(pts[:-1]):
            t = (pts[i + 1] - p).normalized()
            up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            a = t.cross(up).normalized()
            b = t.cross(a)
            rings.append([bm.verts.new(p + (a * math.cos(k * 2 * math.pi / seg) + b * math.sin(k * 2 * math.pi / seg)) * r)
                          for k in range(seg)])
        for A, B in zip(rings, rings[1:] + rings[:1]):
            for k in range(seg):
                bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob

    for side, mat, name in (("l", mats["WatchBand"], "Watch"), ("r", mats["Cord"], "Bracelet")):
        e, h = J[f"{side}-elbow"], J[f"{side}-hand"]
        axis = h - e
        centre = h - axis / np.linalg.norm(axis) * 0.03
        pts, u, w, r = _ring_around(bv[(lab == f"{side}_farm") | (lab == f"{side}_hand")], centre, axis,
                                    0.0045 if name == "Watch" else 0.0035)
        ob = tube_obj(name, pts, 0.0042 if name == "Watch" else 0.0018, mat)
        out[name] = ob
        if name == "Watch":  # the case and dial on the back of the wrist (facing out, away from the body)
            out_dir = np.array([1.0, 0.0, 0.0]) if side == "l" else np.array([-1.0, 0.0, 0.0])
            cands = [(np.dot(np.array(p) - centre, out_dir), p) for p in pts]
            top = Vector(max(cands, key=lambda q: q[0])[1])
            nn = (top - Vector(centre)).normalized()
            bm = bmesh.new()
            mat4 = Matrix.Translation(top + nn * 0.004) @ nn.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.0185, radius2=0.0175, depth=0.0085,
                                  matrix=mat4)
            me = bpy.data.meshes.new("WatchCase")
            bm.to_mesh(me)
            bm.free()
            for p in me.polygons:
                p.use_smooth = True
            me.materials.append(mats["Steel"])
            case = bpy.data.objects.new("WatchCase", me)
            coll.objects.link(case)
            out["WatchCase"] = case
            bm = bmesh.new()
            mat4 = Matrix.Translation(top + nn * 0.0086) @ nn.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=0.015, matrix=mat4)
            me = bpy.data.meshes.new("WatchDial")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mats["Dial"])
            dial = bpy.data.objects.new("WatchDial", me)
            coll.objects.link(dial)
            out["WatchDial"] = dial

    # chain: rests on the collarbones and dips at the front, just over the tee collar
    from mathutils import kdtree
    sel = np.nonzero((lab == "torso") | (lab == "neck"))[0]
    kd = kdtree.KDTree(len(sel))
    for k, i in enumerate(sel):
        kd.insert(bv[i], k)
    kd.balance()
    nc = np.array([0.0, J["neck"][1], clav])
    pts = []
    for a in np.linspace(0, 2 * math.pi, 64, endpoint=False):
        front = max(0.0, -math.cos(a))
        z = clav + 0.035 - 0.05 * front ** 2
        d = np.array([math.sin(a), -math.cos(a), 0.0])
        best = None
        for co, k, dist in kd.find_range((nc[0], nc[1], z), 0.12):
            i = sel[k]
            rel = bv[i] - nc
            if abs(bv[i][2] - z) < 0.01 and np.dot(rel[:2], d[:2]) > 0:
                score = np.dot(rel[:2], d[:2]) - 3 * np.linalg.norm(rel[:2] - d[:2] * np.dot(rel[:2], d[:2]))
                if best is None or score > best[0]:
                    best = (score, i)
        if best:
            i = best[1]
            pts.append(Vector(bv[i] + nrm[i] * (0.0135 if front > 0.3 else 0.006)))
    if len(pts) > 8:
        pts.append(pts[0])
        out["Chain"] = tube_obj("Chain", pts, 0.0011, mats["Silver"], seg=6)
    return out


def _skin_tint(body, bv, nrm, lab, J):
    """Colour attribute 'tint': R = flush (lips, cheeks, nose, ears, knuckles, elbows, knees),
    G = lips, B = beard shadow."""
    n = len(bv)
    tint = np.zeros((n, 4))
    tint[:, 3] = 1
    head = lab == "head"
    mouth = J["mouth"]
    hv = bv[head]
    near_mouth = hv[(np.abs(hv[:, 0]) < 0.006) & (np.abs(hv[:, 2] - mouth[2]) < 0.004)]
    lip_front = near_mouth[:, 1].min() if len(near_mouth) else mouth[1] - 0.05
    eye_z = J["l-eye"][2]
    face_front = hv[:, 1].min()
    nose = hv[hv[:, 1].argmin()]
    max_x = np.abs(hv[:, 0]).max()
    for i in range(n):
        p = bv[i]
        r = g = b = 0.0
        if head[i]:
            lx, lz, ly = p[0] / 0.027, (p[2] - (mouth[2] + 0.001)) / 0.013, (p[1] - lip_front) / 0.018
            dl = lx * lx + lz * lz + ly * ly
            g = max(0.0, 1 - dl) ** 0.6
            for s in (-1, 1):
                ch = np.array([s * 0.042, face_front + 0.035, eye_z - 0.032])
                r = max(r, 0.45 * max(0.0, 1 - np.linalg.norm(p - ch) / 0.028))
            r = max(r, 0.4 * max(0.0, 1 - np.linalg.norm(p - nose) / 0.02))
            if abs(p[0]) > max_x - 0.025:
                r = max(r, 0.4)
            # beard shadow: lower face below the nose, front + sides, not the lips
            if p[2] < nose[2] - 0.012 and nrm[i][2] < 0.6 and p[1] < J["head"][1] + 0.02:
                b = min(1.0, (nose[2] - 0.012 - p[2]) / 0.02) * (1 - g)
                if p[2] < J["jaw"][2] - 0.035:
                    b *= max(0.0, 1 - (J["jaw"][2] - 0.035 - p[2]) / 0.02)
        elif lab[i] in ("l_hand", "r_hand"):
            r = 0.3
        for jn in ("l-elbow", "r-elbow", "l-knee", "r-knee"):
            r = max(r, 0.3 * max(0.0, 1 - np.linalg.norm(p - J[jn]) / 0.05))
        tint[i, :3] = (r, g, b)
    attr = body.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", tint.ravel())
    t2 = np.zeros((n, 4))
    t2[:, 3] = 1
    for i in np.nonzero(head)[0]:
        p = bv[i]
        for side in ("l", "r"):
            e = J[f"{side}-eye"]
            dx, dz = abs(p[0] - e[0]), p[2] - e[2]
            if p[1] < e[1] + 0.01 and dx < 0.026:
                if -0.026 < dz < -0.008:  # under-eye
                    t2[i, 0] = max(t2[i, 0], (1 - dx / 0.026) * (1 - abs(dz + 0.016) / 0.01))
                if 0.004 < dz < 0.016:  # upper lid / crease
                    t2[i, 1] = max(t2[i, 1], (1 - dx / 0.026) * (1 - abs(dz - 0.01) / 0.006))
    t2[:, :3] = np.clip(t2[:, :3], 0, 1)
    a2 = body.data.color_attributes.new("tint2", "FLOAT_COLOR", "POINT")
    a2.data.foreach_set("color", t2.ravel())
