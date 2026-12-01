"""
MakeHuman hm08 base mesh + macro targets, without MakeHuman.

  load()                       -> Base: verts (N,3) in MakeHuman space (decimetres, Y up, +Z front),
                                  uvs, faces per group [(vert idx, uv idx)], joint centroids
  macro(base, **sliders)       -> morphed vertex array (male / young / caucasian with muscle, weight,
                                  height and proportions sliders blended the way MakeHuman does)
  to_blender(v)                -> metres, Z up, front facing -Y
  fit_proxy(mhclo, obj, verts) -> a proxy mesh (eyes) re-fitted to the morphed body
"""

import os
import re

import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mh")
TARGETS = os.path.join(HERE, "targets")


class Base:
    pass


def load(path=os.path.join(HERE, "base.obj")):
    verts, uvs, groups = [], [], {}
    cur = None
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                verts.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                uvs.append([float(x) for x in line.split()[1:3]])
            elif line.startswith("g "):
                cur = line.split(None, 1)[1].strip()
                groups.setdefault(cur, [])
            elif line.startswith("f "):
                face = []
                for tok in line.split()[1:]:
                    a = tok.split("/")
                    face.append((int(a[0]) - 1, int(a[1]) - 1 if len(a) > 1 and a[1] else -1))
                groups[cur].append(face)
    b = Base()
    b.verts = np.array(verts, dtype=np.float64)
    b.uvs = np.array(uvs, dtype=np.float64)
    b.groups = groups
    b.joint_verts = {g[6:]: sorted({i for fc in fs for i, _ in fc}) for g, fs in groups.items() if g.startswith("joint-")}
    return b


_CACHE = {}


def target(name):
    if name not in _CACHE:
        idx, off = [], []
        with open(os.path.join(TARGETS, name)) as f:
            for line in f:
                if not line.strip() or line.startswith("#"):
                    continue
                p = line.split()
                idx.append(int(p[0]))
                off.append([float(x) for x in p[1:4]])
        _CACHE[name] = (np.array(idx, dtype=np.int64), np.array(off, dtype=np.float64).reshape(-1, 3))
    return _CACHE[name]


def _three(v):
    """slider 0..1 -> {min, average, max} weights."""
    if v < 0.5:
        return {"min": (0.5 - v) * 2, "average": 1 - (0.5 - v) * 2, "max": 0.0}
    return {"min": 0.0, "average": 1 - (v - 0.5) * 2, "max": (v - 0.5) * 2}


def macro(base, muscle=0.5, weight=0.5, height=0.5, proportions=0.5, details=None):
    v = base.verts.copy()
    mus = _three(muscle)
    wgt = _three(weight)

    def add(name, w):
        if w <= 1e-6:
            return
        idx, off = target(name)
        v[idx] += off * w

    add("caucasian-male-young.target", 1.0)
    for m, mw in mus.items():
        if m == "min" or mw <= 0:
            continue
        mname = m + "muscle"
        for w, ww in wgt.items():
            k = mw * ww
            if k <= 0:
                continue
            combo = f"male-young-{mname}-{w}weight"
            add(f"universal-{combo}.target", k)
            if height > 0.5:
                add(f"height-{combo}-maxheight.target", k * (height - 0.5) * 2)
            elif height < 0.5:
                add(f"height-{combo}-minheight.target", k * (0.5 - height) * 2)
            if proportions > 0.5:
                add(f"proportions-{combo}-idealproportions.target", k * (proportions - 0.5) * 2)
    for name, w in (details or {}).items():  # face / body detail modifiers, e.g. "torso_torso-vshape-incr"
        add(name + ".target", w)
    return v


def to_blender(v):
    """MakeHuman decimetres (Y up, +Z front) -> metres, Z up, front -Y."""
    v = np.asarray(v)
    return np.stack([v[..., 0] * 0.1, -v[..., 2] * 0.1, v[..., 1] * 0.1], axis=-1)


def joints(base, verts):
    return {name: verts[idx].mean(axis=0) for name, idx in base.joint_verts.items()}


def fit_proxy(mhclo_path, verts):
    """Fit an .mhclo proxy to morphed base verts. Returns (proxy verts, faces) in MakeHuman space."""
    scales = {}
    refs = []
    obj = None
    in_verts = False
    with open(mhclo_path) as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                if in_verts and not s:
                    in_verts = False
                continue
            p = s.split()
            if p[0] == "obj_file":
                obj = os.path.join(os.path.dirname(mhclo_path), p[1])
            elif p[0] in ("x_scale", "y_scale", "z_scale"):
                scales[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
            elif p[0] == "verts":
                in_verts = True
            elif in_verts and re.match(r"^\d", p[0]):
                if len(p) == 1:
                    refs.append(((int(p[0]), 0, 0), (1.0, 0, 0), (0, 0, 0)))
                else:
                    refs.append(((int(p[0]), int(p[1]), int(p[2])), tuple(float(x) for x in p[3:6]),
                                 tuple(float(x) for x in p[6:9])))
            elif in_verts:
                in_verts = False
    sc = []
    for axis in "xyz":
        a, b, d = scales[axis]
        sc.append(abs(verts[a][("xyz".index(axis))] - verts[b][("xyz".index(axis))]) / d)
    sc = np.array(sc)
    out = []
    for (i, j, k), (wi, wj, wk), off in refs:
        out.append(verts[i] * wi + verts[j] * wj + verts[k] * wk + np.array(off) * sc)
    pv, faces = [], []
    with open(obj) as f:
        for line in f:
            if line.startswith("f "):
                faces.append([int(t.split("/")[0]) - 1 for t in line.split()[1:]])
    return np.array(out), faces
