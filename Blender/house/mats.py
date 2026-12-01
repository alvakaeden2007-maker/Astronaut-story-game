"""
Procedural PBR materials (Cycles). Every material is built from noise / wave / brick / voronoi
textures in object space, so nothing needs UVs or image files:

  wood        grain (stretched distorted waves) + optional plank layout with per-plank tone
  fabric      woven bump + sheen          carpet / towel   dense pile bump
  tile        brick-node grid with grout   marble           veined, clear-coated
  brick       running bond + mortar        shingle          staggered courses + granule bump
  siding      lap-board shadow lines       paint / satin    orange-peel bump, slight mottling
  metal       (brushed) metal              glass / mirror / porcelain / plastic / leather
  foliage     voronoi leaf clumps + translucency       bark, grass, mulch, concrete, asphalt
  flame / emit / lampshade (translucent)

ROBLOX maps each material to the closest Roblox Material + colour for the manifest (procedural
shading does not survive FBX export; the importer gets plain colours).
"""

import bpy

_CACHE = {}
ROBLOX = {}


def _sock(sockets, key):
    for s in sockets:
        if s.identifier == key or s.name == key:
            return s
    raise KeyError(key)


class G:
    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def set(self, node, values):
        for k, v in values.items():
            s = _sock(node.inputs, k)
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, s)
            elif isinstance(v, tuple) and len(v) == 3 and len(s.default_value) == 4:
                s.default_value = (*v, 1.0)
            else:
                s.default_value = v
        return node

    # -- sources ------------------------------------------------------------------------------
    def coord(self, plane=None, space="Object"):
        v = self.node("ShaderNodeTexCoord").outputs[space]
        if plane is None:
            return v
        sep = self.node("ShaderNodeSeparateXYZ")
        self.link(v, sep.inputs[0])
        comb = self.node("ShaderNodeCombineXYZ")
        if plane == "UZ":  # vertical surfaces facing either axis: (x + y, z)
            self.link(self.math("ADD", sep.outputs[0], sep.outputs[1]), comb.inputs[0])
            self.link(sep.outputs[2], comb.inputs[1])
        elif plane == "XZ":
            self.link(sep.outputs[0], comb.inputs[0])
            self.link(sep.outputs[2], comb.inputs[1])
        elif plane == "YZ":
            self.link(sep.outputs[1], comb.inputs[0])
            self.link(sep.outputs[2], comb.inputs[1])
        return comb.outputs[0]

    def mapping(self, v, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        m = self.node("ShaderNodeMapping")
        self.link(v, m.inputs["Vector"])
        m.inputs["Scale"].default_value = scale
        m.inputs["Rotation"].default_value = rot
        m.inputs["Location"].default_value = loc
        return m.outputs[0]

    def sep(self, v, i):
        s = self.node("ShaderNodeSeparateXYZ")
        self.link(v, s.inputs[0])
        return s.outputs[i]

    # -- textures -----------------------------------------------------------------------------
    def noise(self, v, scale, detail=4.0, rough=0.5, distortion=0.0):
        n = self.node("ShaderNodeTexNoise")
        self.link(v, n.inputs["Vector"])
        self.set(n, {"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": distortion})
        return _out(n, "Fac")

    def noise_col(self, v, scale, detail=4.0):
        n = self.node("ShaderNodeTexNoise")
        self.link(v, n.inputs["Vector"])
        self.set(n, {"Scale": scale, "Detail": detail})
        return n.outputs["Color"]

    def wave(self, v, scale, distortion=0.0, detail=2.0, direction="X", kind="BANDS", profile="SIN", dscale=1.0):
        n = self.node("ShaderNodeTexWave", wave_type=kind, wave_profile=profile)
        if kind == "BANDS":
            n.bands_direction = direction
        else:
            n.rings_direction = "SPHERICAL"
        self.link(v, n.inputs["Vector"])
        self.set(n, {"Scale": scale, "Distortion": distortion, "Detail": detail, "Detail Scale": dscale})
        return _out(n, "Fac")

    def voronoi(self, v, scale, out="Distance", feature="F1", rand=1.0):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.link(v, n.inputs["Vector"])
        self.set(n, {"Scale": scale, "Randomness": rand})
        return n.outputs[out]

    def brick(self, v, c1, c2, mortar, width, height, msize=0.03, offset=0.5, bias=0.0, smooth=0.1):
        n = self.node("ShaderNodeTexBrick", offset=offset, offset_frequency=2, squash=1.0, squash_frequency=2)
        self.link(v, n.inputs["Vector"])
        self.set(n, {"Color1": (*c1, 1), "Color2": (*c2, 1), "Mortar": (*mortar, 1), "Scale": 1.0,
                     "Mortar Size": msize, "Mortar Smooth": smooth, "Bias": bias, "Brick Width": width,
                     "Row Height": height})
        return n.outputs["Color"], _out(n, "Fac")

    def checker(self, v, c1, c2, scale):
        n = self.node("ShaderNodeTexChecker")
        self.link(v, n.inputs["Vector"])
        self.set(n, {"Color1": (*c1, 1), "Color2": (*c2, 1), "Scale": scale})
        return n.outputs["Color"]

    # -- maths --------------------------------------------------------------------------------
    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(x, bpy.types.NodeSocket):
                self.link(x, n.inputs[i])
            else:
                n.inputs[i].default_value = x
        return n.outputs[0]

    def ramp(self, fac, stops, interp="LINEAR"):
        n = self.node("ShaderNodeValToRGB")
        n.color_ramp.interpolation = interp
        els = n.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (pos, col) in zip(els, stops):
            e.position = pos
            e.color = (*col, 1) if len(col) == 3 else col
        self.link(fac, n.inputs["Fac"])
        return n.outputs["Color"]

    def vramp(self, fac, stops):
        """Value ramp: [(pos, value)] -> float."""
        return self.sep(self.ramp(fac, [(p, (v, v, v)) for p, v in stops]), 0)

    def mix(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        for key, x in (("Factor_Float", fac), ("A_Color", a), ("B_Color", b)):
            s = _sock(n.inputs, key)
            if isinstance(x, bpy.types.NodeSocket):
                self.link(x, s)
            else:
                s.default_value = (*x, 1) if isinstance(x, tuple) and len(x) == 3 else x
        return _sock(n.outputs, "Result_Color")

    def bump(self, height, strength, dist=0.05, normal=None):
        n = self.node("ShaderNodeBump")
        self.set(n, {"Strength": strength, "Distance": dist, "Height": height})
        if normal is not None:
            self.link(normal, n.inputs["Normal"])
        return n.outputs["Normal"]

    # -- shaders ------------------------------------------------------------------------------
    def bsdf(self, values, connect=True):
        b = self.node("ShaderNodeBsdfPrincipled")
        self.set(b, values)
        if connect:
            self.link(b.outputs[0], self.out.inputs["Surface"])
        return b


def _out(node, name):
    for key in (name, "Fac", "Factor"):
        if key in node.outputs:
            return node.outputs[key]
    return node.outputs[0]


def _scale(rgb, k):
    return tuple(min(1.0, c * k) for c in rgb)


# ---------------------------------------------------------------------------------------------
# material kinds
# ---------------------------------------------------------------------------------------------
def k_paint(g, rgb, rough=0.78, mottle=0.04, bump=0.025):
    v = g.coord()
    n = g.noise(v, 6.0, 3)
    col = g.ramp(n, [(0.3, _scale(rgb, 1 - mottle)), (0.7, _scale(rgb, 1 + mottle))])
    nb = g.bump(g.noise(v, 90.0, 2), bump, 0.02)
    g.bsdf({"Base Color": col, "Roughness": rough, "Normal": nb})


def k_satin(g, rgb, rough=0.35):
    k_paint(g, rgb, rough, 0.015, 0.012)


def k_wood(g, light, dark, scale=1.0, rough=0.42, planks=None, coat=0.0, axis="X"):
    v = g.coord()
    st = (0.18 * scale, 3.0 * scale, 3.0 * scale) if axis == "X" else (3.0 * scale, 0.18 * scale, 3.0 * scale)
    vm = g.mapping(v, st)
    n = g.noise(vm, 1.5, 6, 0.55, 0.6)
    wv = g.wave(vm, 1.6, distortion=7.0, detail=4, direction="Y" if axis == "X" else "X", dscale=1.5)
    fac = g.math("MULTIPLY_ADD", wv, 0.6, g.math("MULTIPLY", n, 0.45))
    col = g.ramp(fac, [(0.25, dark), (0.65, light), (0.95, _scale(light, 1.08))])
    height = wv
    if planks:
        pw, ph = planks
        tone, gap = g.brick(g.coord(), (1.0, 1.0, 1.0), (0.78, 0.76, 0.72), (0.15, 0.12, 0.1), pw, ph,
                            msize=0.025, offset=0.37, bias=0.0, smooth=0.0)
        col = g.mix(1.0, col, tone, "MULTIPLY")
        height = g.math("SUBTRACT", g.math("MULTIPLY", wv, 0.15), gap)
    rgh = g.vramp(n, [(0.3, rough - 0.08), (0.8, rough + 0.1)])
    nb = g.bump(height, 0.25 if planks else 0.08, 0.04)
    g.bsdf({"Base Color": col, "Roughness": rgh, "Normal": nb, "Coat Weight": coat, "Coat Roughness": 0.15})


def k_fabric(g, rgb, scale=110.0, sheen=0.6, rough=0.92, pattern=None):
    v = g.coord()
    a = g.wave(v, scale, direction="X", profile="SAW")
    b = g.wave(v, scale, direction="Y", profile="SAW")
    weave = g.math("MULTIPLY", a, b)
    n = g.noise(v, 4.0, 3)
    col = g.ramp(n, [(0.3, _scale(rgb, 0.92)), (0.7, _scale(rgb, 1.05))])
    if pattern == "stripe":
        st = g.wave(v, 2.2, direction="Z", profile="SAW")
        col = g.mix(g.math("GREATER_THAN", st, 0.8), col, (0.92, 0.9, 0.84))
    elif pattern == "dots":
        d = g.voronoi(g.mapping(v, (3, 3, 3)), 1.0)
        col = g.mix(g.math("LESS_THAN", d, 0.18), col, (0.95, 0.85, 0.35))
    elif pattern == "plaid":
        sx = g.wave(v, 1.5, direction="X", profile="SAW")
        sz = g.wave(v, 1.5, direction="Z", profile="SAW")
        col = g.mix(g.math("MULTIPLY", g.math("GREATER_THAN", sx, 0.7), 0.5), col, (0.85, 0.82, 0.75))
        col = g.mix(g.math("MULTIPLY", g.math("GREATER_THAN", sz, 0.7), 0.5), col, (0.1, 0.12, 0.2))
    nb = g.bump(g.math("ADD", weave, g.math("MULTIPLY", n, 0.5)), 0.18, 0.02)
    g.bsdf({"Base Color": col, "Roughness": rough, "Normal": nb, "Sheen Weight": sheen, "Sheen Roughness": 0.4})


def k_carpet(g, rgb, scale=260.0, strength=0.45):
    v = g.coord()
    n = g.noise(v, scale, 2, 0.6)
    m = g.noise(v, 3.0, 3)
    col = g.ramp(g.math("ADD", g.math("MULTIPLY", n, 0.5), g.math("MULTIPLY", m, 0.5)),
                 [(0.3, _scale(rgb, 0.85)), (0.7, _scale(rgb, 1.08))])
    g.bsdf({"Base Color": col, "Roughness": 1.0, "Normal": g.bump(n, strength, 0.03), "Sheen Weight": 0.4})


def k_rug(g, colors, scale=1.0, kind="persian"):
    v = g.coord()
    if kind == "persian":
        r1 = g.wave(g.mapping(v, (scale, scale, scale)), 1.2, distortion=3.0, kind="RINGS")
        vo = g.voronoi(g.mapping(v, (scale * 1.4, scale * 1.4, 1)), 2.5, feature="SMOOTH_F1")
        f = g.math("ADD", g.math("MULTIPLY", r1, 0.6), g.math("MULTIPLY", vo, 0.6))
        col = g.ramp(f, [(i / (len(colors) - 1), c) for i, c in enumerate(colors)], "CONSTANT")
    elif kind == "stripe":
        f = g.wave(v, scale, direction="X", profile="SAW")
        col = g.ramp(f, [(i / (len(colors) - 1), c) for i, c in enumerate(colors)], "CONSTANT")
    else:  # geometric diamonds
        a = g.wave(g.mapping(v, (1, 1, 1), (0, 0, 0.785)), scale, direction="X", profile="TRI")
        b = g.wave(g.mapping(v, (1, 1, 1), (0, 0, -0.785)), scale, direction="X", profile="TRI")
        col = g.ramp(g.math("MULTIPLY", a, b), [(i / (len(colors) - 1), c) for i, c in enumerate(colors)], "CONSTANT")
    n = g.noise(v, 220.0, 2, 0.6)
    col = g.mix(g.math("MULTIPLY", n, 0.25), col, (0.0, 0.0, 0.0), "MULTIPLY")
    g.bsdf({"Base Color": col, "Roughness": 1.0, "Normal": g.bump(n, 0.5, 0.03), "Sheen Weight": 0.5})


def k_tile(g, rgb, grout, w, h, plane=None, offset=0.0, gloss=0.12, vary=0.06):
    v = g.coord(plane) if plane else g.coord()
    col, fac = g.brick(v, rgb, _scale(rgb, 1 - vary), grout, w, h, msize=0.035, offset=offset, smooth=0.25)
    n = g.noise(v, 2.0, 3)
    col = g.mix(g.math("MULTIPLY", n, 0.15), col, _scale(rgb, 0.9))
    rgh = g.math("ADD", gloss, g.math("MULTIPLY", fac, 0.7))
    g.bsdf({"Base Color": col, "Roughness": rgh, "Normal": g.bump(g.math("SUBTRACT", 1.0, fac), 0.5, 0.04),
            "Coat Weight": 0.3})


def k_marble(g, base, vein, rough=0.12):
    v = g.coord()
    n = g.noise(v, 0.9, 8, 0.62, 1.5)
    vv = g.mapping(v, (1, 1, 1), (0.3, 0.4, 0.6))
    w = g.wave(vv, 0.35, distortion=14.0, detail=8, direction="DIAGONAL", dscale=2.0)
    f = g.math("ADD", g.math("MULTIPLY", w, 0.75), g.math("MULTIPLY", n, 0.25))
    col = g.ramp(f, [(0.0, base), (0.45, base), (0.5, vein), (0.53, _scale(base, 0.97)), (1.0, base)])
    g.bsdf({"Base Color": col, "Roughness": rough, "Coat Weight": 0.6, "Coat Roughness": 0.05})


def k_brick(g, rgb, mortar=(0.62, 0.6, 0.56), w=0.85, h=0.3, plane="UZ", rough=0.9):
    v = g.coord(plane)
    col, fac = g.brick(v, rgb, _scale(rgb, 0.78), mortar, w, h, msize=0.025, smooth=0.15, bias=0.1)
    n = g.noise(g.coord(), 9.0, 6)
    col = g.mix(g.math("MULTIPLY", n, 0.35), col, _scale(rgb, 0.55))
    hgt = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, fac), 0.8), g.math("MULTIPLY", n, 0.2))
    g.bsdf({"Base Color": col, "Roughness": rough, "Normal": g.bump(hgt, 0.7, 0.05)})


def k_shingle(g, rgb, plane="XZ"):
    v = g.coord(plane)
    col, fac = g.brick(v, rgb, _scale(rgb, 0.7), _scale(rgb, 0.35), 1.15, 0.42, msize=0.018, offset=0.5,
                       smooth=0.0, bias=0.15)
    gran = g.noise(g.coord(), 160.0, 2, 0.7)
    col = g.mix(g.math("MULTIPLY", gran, 0.35), col, _scale(rgb, 1.6))
    course = g.wave(v, 1.0, direction="Y", profile="SAW")  # bands along the slope = each course's taper
    hgt = g.math("ADD", g.math("MULTIPLY", course, 0.5), g.math("SUBTRACT", g.math("MULTIPLY", gran, 0.15), fac))
    g.bsdf({"Base Color": col, "Roughness": 0.95, "Normal": g.bump(hgt, 0.8, 0.06)})


def k_siding(g, rgb, exposure=0.62):
    v = g.coord()
    z = g.sep(v, 2)
    saw = g.math("FRACT", g.math("DIVIDE", z, exposure))
    edge = g.vramp(saw, [(0.0, 0.0), (0.08, 1.0), (1.0, 0.75)])
    grain = g.noise(g.mapping(v, (0.15, 0.15, 6.0)), 3.0, 5, 0.6)
    col = g.ramp(g.math("MULTIPLY", edge, 1.0), [(0.0, _scale(rgb, 0.7)), (0.25, rgb), (1.0, _scale(rgb, 1.03))])
    hgt = g.math("ADD", edge, g.math("MULTIPLY", grain, 0.05))
    g.bsdf({"Base Color": col, "Roughness": 0.55, "Normal": g.bump(hgt, 0.7, 0.08)})


def k_metal(g, rgb, rough=0.3, brushed=False, metallic=1.0):
    v = g.coord()
    if brushed:
        n = g.noise(g.mapping(v, (1.0, 60.0, 60.0)), 3.0, 3)
        rgh = g.vramp(n, [(0.2, rough * 0.7), (0.8, rough * 1.3)])
        g.bsdf({"Base Color": rgb, "Metallic": metallic, "Roughness": rgh, "Normal": g.bump(n, 0.05, 0.01)})
    else:
        g.bsdf({"Base Color": rgb, "Metallic": metallic, "Roughness": rough})


def k_leather(g, rgb):
    v = g.coord()
    vo = g.voronoi(v, 40.0, feature="SMOOTH_F1")
    n = g.noise(v, 3.0, 4)
    col = g.ramp(n, [(0.2, _scale(rgb, 0.75)), (0.8, _scale(rgb, 1.15))])
    g.bsdf({"Base Color": col, "Roughness": 0.42, "Coat Weight": 0.2, "Normal": g.bump(vo, 0.25, 0.01),
            "Sheen Weight": 0.1})


def k_plastic(g, rgb, rough=0.35, coat=0.0):
    g.bsdf({"Base Color": rgb, "Roughness": rough, "Coat Weight": coat})


def k_porcelain(g, rgb=(0.95, 0.95, 0.94)):
    g.bsdf({"Base Color": rgb, "Roughness": 0.06, "Coat Weight": 0.8, "Coat Roughness": 0.02})


def k_glass(g, rgb=(0.97, 0.99, 1.0), rough=0.0, ior=1.45):
    """Glass that lets light through to shadow/diffuse rays (sun and sky reach the rooms)."""
    b = g.bsdf({"Base Color": rgb, "Roughness": rough, "Transmission Weight": 1.0, "IOR": ior}, connect=False)
    lp = g.node("ShaderNodeLightPath")
    fac = g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"])
    tr = g.node("ShaderNodeBsdfTransparent")
    g.set(tr, {"Color": (*rgb, 1)})
    mx = g.node("ShaderNodeMixShader")
    g.link(fac, mx.inputs[0])
    g.link(b.outputs[0], mx.inputs[1])
    g.link(tr.outputs[0], mx.inputs[2])
    g.link(mx.outputs[0], g.out.inputs["Surface"])


def k_mirror(g):
    g.bsdf({"Base Color": (0.92, 0.93, 0.94), "Metallic": 1.0, "Roughness": 0.01})


def k_emit(g, rgb, strength):
    e = g.node("ShaderNodeEmission")
    g.set(e, {"Color": (*rgb, 1), "Strength": strength})
    g.link(e.outputs[0], g.out.inputs["Surface"])


def k_shade(g, rgb):
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.set(tr, {"Color": (*rgb, 1)})
    df = g.node("ShaderNodeBsdfDiffuse")
    v = g.coord()
    weave = g.math("MULTIPLY", g.wave(v, 120, direction="X"), g.wave(v, 120, direction="Z"))
    g.set(df, {"Color": (*rgb, 1), "Normal": g.bump(weave, 0.1, 0.01)})
    mx = g.node("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.55
    g.link(df.outputs[0], mx.inputs[1])
    g.link(tr.outputs[0], mx.inputs[2])
    g.link(mx.outputs[0], g.out.inputs["Surface"])


def k_flame(g, height=2.6):
    v = g.coord()
    z = g.sep(v, 2)
    t = g.math("DIVIDE", z, height, clamp=True)
    n = g.noise(g.mapping(v, (1, 1, 0.5)), 3.0, 3)
    t = g.math("ADD", t, g.math("MULTIPLY", g.math("SUBTRACT", n, 0.5), 0.25), clamp=True)
    col = g.ramp(t, [(0.0, (1.0, 0.85, 0.45)), (0.25, (1.0, 0.62, 0.16)), (0.6, (1.0, 0.36, 0.05)),
                     (1.0, (0.7, 0.12, 0.02))])
    e = g.node("ShaderNodeEmission")
    g.link(col, e.inputs["Color"])
    g.link(g.vramp(t, [(0.0, 40.0), (0.5, 22.0), (1.0, 6.0)]), e.inputs["Strength"])
    tr = g.node("ShaderNodeBsdfTransparent")
    mx = g.node("ShaderNodeMixShader")
    g.link(g.vramp(t, [(0.0, 0.0), (0.55, 0.15), (1.0, 0.85)]), mx.inputs[0])
    g.link(e.outputs[0], mx.inputs[1])
    g.link(tr.outputs[0], mx.inputs[2])
    g.link(mx.outputs[0], g.out.inputs["Surface"])


def k_ember(g):
    v = g.coord()
    n = g.voronoi(v, 6.0)
    col = g.ramp(n, [(0.0, (1.0, 0.45, 0.08)), (0.35, (0.5, 0.08, 0.01)), (0.6, (0.05, 0.03, 0.02))])
    st = g.vramp(n, [(0.0, 12.0), (0.4, 1.0), (0.6, 0.0)])
    g.bsdf({"Base Color": (0.05, 0.04, 0.03), "Roughness": 0.9, "Emission Color": col, "Emission Strength": st})


def k_foliage(g, dark, light, scale=4.0, sss=0.25):
    v = g.coord()
    vo = g.voronoi(v, scale, feature="F1")
    cell = g.voronoi(v, scale, out="Color")
    n = g.noise(v, 1.2, 4)
    tone = g.math("ADD", g.math("MULTIPLY", g.sep(cell, 0), 0.6), g.math("MULTIPLY", n, 0.5))
    col = g.ramp(tone, [(0.15, dark), (0.55, light), (0.9, _scale(light, 1.25))])
    shade = g.math("SUBTRACT", 1.0, vo)
    col = g.mix(g.math("MULTIPLY", vo, 0.6), col, _scale(dark, 0.5))
    g.bsdf({"Base Color": col, "Roughness": 0.55, "Normal": g.bump(shade, 0.9, 0.15),
            "Subsurface Weight": sss, "Subsurface Radius": (0.4, 0.8, 0.2), "Subsurface Scale": 0.1})


def k_leaf(g, rgb):
    v = g.coord()
    n = g.noise(v, 6.0, 3)
    col = g.ramp(n, [(0.3, _scale(rgb, 0.8)), (0.7, _scale(rgb, 1.15))])
    g.bsdf({"Base Color": col, "Roughness": 0.4, "Subsurface Weight": 0.3, "Subsurface Radius": (0.3, 0.8, 0.2),
            "Subsurface Scale": 0.05, "Coat Weight": 0.2})


def k_bark(g, rgb):
    v = g.coord()
    vm = g.mapping(v, (6.0, 6.0, 0.6))
    n = g.noise(vm, 2.5, 8, 0.65, 1.0)
    w = g.wave(vm, 2.0, distortion=6, direction="X")
    f = g.math("ADD", g.math("MULTIPLY", n, 0.6), g.math("MULTIPLY", w, 0.4))
    col = g.ramp(f, [(0.2, _scale(rgb, 0.45)), (0.6, rgb), (0.9, _scale(rgb, 1.4))])
    g.bsdf({"Base Color": col, "Roughness": 0.95, "Normal": g.bump(f, 1.0, 0.1)})


def k_grass(g):
    v = g.coord()
    big = g.noise(v, 0.08, 4)
    mid = g.noise(v, 0.9, 4)
    fine = g.noise(v, 45.0, 2, 0.7)
    f = g.math("ADD", g.math("MULTIPLY", big, 0.5), g.math("MULTIPLY", mid, 0.5))
    col = g.ramp(f, [(0.25, (0.07, 0.17, 0.03)), (0.55, (0.13, 0.28, 0.05)), (0.8, (0.24, 0.33, 0.09))])
    col = g.mix(g.math("MULTIPLY", fine, 0.35), col, (0.02, 0.06, 0.01))
    g.bsdf({"Base Color": col, "Roughness": 0.85, "Normal": g.bump(fine, 0.9, 0.08), "Sheen Weight": 0.3})


def k_concrete(g, rgb, joints=None):
    v = g.coord()
    n = g.noise(v, 0.6, 6, 0.6)
    sp = g.noise(v, 70.0, 2, 0.7)
    col = g.ramp(g.math("ADD", g.math("MULTIPLY", n, 0.7), g.math("MULTIPLY", sp, 0.3)),
                 [(0.25, _scale(rgb, 0.82)), (0.75, _scale(rgb, 1.08))])
    hgt = g.math("MULTIPLY", sp, 0.3)
    if joints:
        jc, jf = g.brick(v, (1, 1, 1), (1, 1, 1), (0.35, 0.35, 0.35), joints[0], joints[1], msize=0.012,
                         offset=0.0, smooth=0.0)
        col = g.mix(1.0, col, jc, "MULTIPLY")
        hgt = g.math("SUBTRACT", hgt, jf)
    g.bsdf({"Base Color": col, "Roughness": 0.9, "Normal": g.bump(hgt, 0.35, 0.05)})


def k_pavers(g, rgb, w=1.6, h=0.8):
    v = g.coord()
    col, fac = g.brick(v, rgb, _scale(rgb, 0.8), (0.55, 0.5, 0.42), w, h, msize=0.04, offset=0.5, smooth=0.3,
                       bias=0.2)
    n = g.noise(v, 12.0, 4)
    col = g.mix(g.math("MULTIPLY", n, 0.25), col, _scale(rgb, 0.7))
    g.bsdf({"Base Color": col, "Roughness": 0.85,
            "Normal": g.bump(g.math("SUBTRACT", g.math("MULTIPLY", n, 0.2), fac), 0.6, 0.05)})


def k_asphalt(g):
    v = g.coord()
    vo = g.voronoi(v, 30.0)
    n = g.noise(v, 0.3, 4)
    col = g.ramp(g.math("ADD", g.math("MULTIPLY", vo, 0.6), g.math("MULTIPLY", n, 0.4)),
                 [(0.2, (0.035, 0.035, 0.038)), (0.8, (0.1, 0.1, 0.1))])
    g.bsdf({"Base Color": col, "Roughness": 0.92, "Normal": g.bump(vo, 0.5, 0.03)})


def k_mulch(g):
    v = g.coord()
    vo = g.voronoi(v, 9.0, out="Color")
    d = g.voronoi(v, 9.0)
    col = g.ramp(g.sep(vo, 0), [(0.0, (0.08, 0.035, 0.015)), (1.0, (0.26, 0.13, 0.06))])
    g.bsdf({"Base Color": col, "Roughness": 0.95, "Normal": g.bump(d, 1.0, 0.08)})


def k_art(g, palette, kind="abstract"):
    v = g.coord()
    if kind == "landscape":
        z = g.sep(v, 2)
        n = g.noise(v, 2.0, 5)
        f = g.math("ADD", g.math("MULTIPLY", z, 0.35), g.math("MULTIPLY", g.math("SUBTRACT", n, 0.5), 0.25))
        f = g.math("ADD", f, 0.5)
    elif kind == "waves":
        f = g.wave(v, 1.2, distortion=4.0, direction="Z")
    else:
        f = g.math("ADD", g.voronoi(v, 1.6, feature="SMOOTH_F1"), g.math("MULTIPLY", g.noise(v, 1.0, 3), 0.4))
    col = g.ramp(f, [(i / (len(palette) - 1), c) for i, c in enumerate(palette)])
    canvas = g.noise(v, 200.0, 2)
    g.bsdf({"Base Color": col, "Roughness": 0.65, "Normal": g.bump(canvas, 0.15, 0.01)})


def k_screen(g):
    g.bsdf({"Base Color": (0.01, 0.012, 0.015), "Roughness": 0.08, "Coat Weight": 1.0, "Coat Roughness": 0.02})


def k_water(g):
    v = g.coord()
    n = g.noise(v, 3.0, 2)
    g.bsdf({"Base Color": (0.75, 0.88, 0.92), "Roughness": 0.02, "Transmission Weight": 1.0, "IOR": 1.33,
            "Normal": g.bump(n, 0.05, 0.02)})


# ---------------------------------------------------------------------------------------------
# the catalogue: name -> (builder, kwargs, roblox material)
# ---------------------------------------------------------------------------------------------
def _paint(rgb):
    return (k_paint, {"rgb": rgb}, "SmoothPlastic")


SPEC = {
    # exterior
    "Siding": (k_siding, {"rgb": (0.50, 0.60, 0.66)}, "WoodPlanks"),
    "Trim": (k_satin, {"rgb": (0.88, 0.87, 0.84)}, "SmoothPlastic"),
    "Shingle_X": (k_shingle, {"rgb": (0.13, 0.13, 0.14), "plane": "XZ"}, "RoofShingles"),
    "Shingle_Y": (k_shingle, {"rgb": (0.13, 0.13, 0.14), "plane": "YZ"}, "RoofShingles"),
    "Brick": (k_brick, {"rgb": (0.42, 0.16, 0.10)}, "Brick"),
    "Stone": (k_concrete, {"rgb": (0.45, 0.43, 0.40)}, "Slate"),
    "Glass": (k_glass, {}, "Glass"),
    "Glass_Frosted": (k_glass, {"rough": 0.35}, "Glass"),
    "Door_Front": (k_satin, {"rgb": (0.30, 0.05, 0.05), "rough": 0.25}, "SmoothPlastic"),
    "Shutter": (k_satin, {"rgb": (0.08, 0.12, 0.18), "rough": 0.4}, "SmoothPlastic"),
    "Concrete": (k_concrete, {"rgb": (0.55, 0.54, 0.51), "joints": (6.0, 6.0)}, "Concrete"),
    "Concrete_Plain": (k_concrete, {"rgb": (0.58, 0.57, 0.54)}, "Concrete"),
    "Pavers": (k_pavers, {"rgb": (0.48, 0.42, 0.36)}, "Cobblestone"),
    "Asphalt": (k_asphalt, {}, "Asphalt"),
    "Grass": (k_grass, {}, "Grass"),
    "Mulch": (k_mulch, {}, "Ground"),
    "Bush": (k_foliage, {"dark": (0.03, 0.09, 0.02), "light": (0.10, 0.25, 0.05), "scale": 5.0}, "LeafyGrass"),
    "Bush_Light": (k_foliage, {"dark": (0.05, 0.12, 0.03), "light": (0.2, 0.33, 0.07), "scale": 6.0}, "LeafyGrass"),
    "Tree_Leaf": (k_foliage, {"dark": (0.04, 0.1, 0.02), "light": (0.15, 0.3, 0.06), "scale": 2.2}, "LeafyGrass"),
    "Hydrangea": (k_foliage, {"dark": (0.35, 0.42, 0.75), "light": (0.7, 0.72, 0.95), "scale": 14.0,
                              "sss": 0.1}, "Fabric"),
    "Flower_Pink": (k_foliage, {"dark": (0.55, 0.1, 0.25), "light": (0.95, 0.5, 0.65), "scale": 18.0}, "Fabric"),
    "Bark": (k_bark, {"rgb": (0.2, 0.15, 0.11)}, "Wood"),
    "Metal_Black": (k_metal, {"rgb": (0.03, 0.03, 0.03), "rough": 0.4, "metallic": 0.6}, "Metal"),
    "Gutter": (k_satin, {"rgb": (0.88, 0.87, 0.84), "rough": 0.3}, "SmoothPlastic"),
    # interior finishes
    "Paint_White": _paint((0.86, 0.85, 0.82)),
    "Paint_Greige": _paint((0.72, 0.67, 0.58)),
    "Paint_Sage": _paint((0.50, 0.56, 0.45)),
    "Paint_Navy": _paint((0.11, 0.16, 0.25)),
    "Paint_Mist": _paint((0.62, 0.66, 0.67)),
    "Paint_Aqua": _paint((0.50, 0.66, 0.66)),
    "Paint_Sky": _paint((0.52, 0.64, 0.76)),
    "Paint_Blush": _paint((0.76, 0.60, 0.55)),
    "Wood_Oak": (k_wood, {"light": (0.52, 0.33, 0.17), "dark": (0.30, 0.17, 0.08), "planks": (9.0, 0.75),
                          "coat": 0.35, "scale": 1.3}, "WoodPlanks"),
    "Wood_Deck": (k_wood, {"light": (0.45, 0.32, 0.22), "dark": (0.28, 0.2, 0.13), "planks": (12.0, 0.9)},
                  "WoodPlanks"),
    "Wood_Walnut": (k_wood, {"light": (0.24, 0.13, 0.07), "dark": (0.10, 0.05, 0.025), "coat": 0.3}, "Wood"),
    "Wood_Light": (k_wood, {"light": (0.62, 0.44, 0.26), "dark": (0.42, 0.27, 0.14), "coat": 0.2}, "Wood"),
    "Wood_Stair": (k_wood, {"light": (0.42, 0.25, 0.12), "dark": (0.22, 0.12, 0.05), "coat": 0.5}, "Wood"),
    "Carpet_Grey": (k_carpet, {"rgb": (0.42, 0.42, 0.42)}, "Carpet"),
    "Carpet_Beige": (k_carpet, {"rgb": (0.62, 0.56, 0.46)}, "Carpet"),
    "Tile_Floor": (k_tile, {"rgb": (0.62, 0.6, 0.57), "grout": (0.4, 0.38, 0.35), "w": 2.2, "h": 2.2}, "CeramicTiles"),
    "Tile_Bath": (k_tile, {"rgb": (0.88, 0.88, 0.87), "grout": (0.55, 0.55, 0.55), "w": 0.8, "h": 0.8},
                  "CeramicTiles"),
    "Tile_Subway": (k_tile, {"rgb": (0.9, 0.9, 0.88), "grout": (0.7, 0.7, 0.68), "w": 0.6, "h": 0.3,
                             "plane": "UZ", "offset": 0.5, "gloss": 0.05}, "CeramicTiles"),
    "Tile_Shower": (k_tile, {"rgb": (0.78, 0.82, 0.82), "grout": (0.6, 0.62, 0.62), "w": 1.2, "h": 0.6,
                             "plane": "UZ", "offset": 0.5, "gloss": 0.05}, "CeramicTiles"),
    "Marble": (k_marble, {"base": (0.85, 0.84, 0.82), "vein": (0.35, 0.35, 0.37)}, "Marble"),
    "Cabinet": (k_satin, {"rgb": (0.30, 0.40, 0.34), "rough": 0.3}, "SmoothPlastic"),
    "Cabinet_White": (k_satin, {"rgb": (0.85, 0.84, 0.8), "rough": 0.3}, "SmoothPlastic"),
    "Stainless": (k_metal, {"rgb": (0.62, 0.62, 0.63), "rough": 0.22, "brushed": True}, "Metal"),
    "Chrome": (k_metal, {"rgb": (0.85, 0.85, 0.86), "rough": 0.05}, "Metal"),
    "Brass": (k_metal, {"rgb": (0.78, 0.58, 0.3), "rough": 0.25}, "Metal"),
    "Black_Plastic": (k_plastic, {"rgb": (0.015, 0.015, 0.017), "rough": 0.45}, "SmoothPlastic"),
    "Screen": (k_screen, {}, "Glass"),
    "Mirror": (k_mirror, {}, "Glass"),
    "Porcelain": (k_porcelain, {}, "Marble"),
    "Fabric_Linen": (k_fabric, {"rgb": (0.55, 0.53, 0.5)}, "Fabric"),
    "Fabric_Navy": (k_fabric, {"rgb": (0.07, 0.1, 0.2)}, "Fabric"),
    "Fabric_Mustard": (k_fabric, {"rgb": (0.62, 0.38, 0.06)}, "Fabric"),
    "Fabric_Cream": (k_fabric, {"rgb": (0.82, 0.78, 0.68)}, "Fabric"),
    "Fabric_Rust": (k_fabric, {"rgb": (0.45, 0.15, 0.07)}, "Fabric"),
    "Fabric_Green": (k_fabric, {"rgb": (0.15, 0.28, 0.2)}, "Fabric"),
    "Fabric_Stripe": (k_fabric, {"rgb": (0.12, 0.2, 0.35), "pattern": "stripe"}, "Fabric"),
    "Fabric_Plaid": (k_fabric, {"rgb": (0.45, 0.1, 0.1), "pattern": "plaid"}, "Fabric"),
    "Leather": (k_leather, {"rgb": (0.28, 0.13, 0.06)}, "Leather"),
    "Linen_White": (k_fabric, {"rgb": (0.9, 0.89, 0.86), "scale": 160.0, "sheen": 0.4}, "Fabric"),
    "Duvet_Blue": (k_fabric, {"rgb": (0.25, 0.35, 0.5), "scale": 140.0}, "Fabric"),
    "Duvet_Grey": (k_fabric, {"rgb": (0.6, 0.6, 0.6), "scale": 140.0}, "Fabric"),
    "Duvet_Kid": (k_fabric, {"rgb": (0.15, 0.45, 0.55), "pattern": "dots"}, "Fabric"),
    "Knit": (k_carpet, {"rgb": (0.75, 0.7, 0.6), "scale": 40.0, "strength": 0.8}, "Fabric"),
    "Towel_White": (k_carpet, {"rgb": (0.9, 0.9, 0.88), "scale": 180.0, "strength": 0.7}, "Fabric"),
    "Towel_Blue": (k_carpet, {"rgb": (0.25, 0.4, 0.55), "scale": 180.0, "strength": 0.7}, "Fabric"),
    "Rug_Persian": (k_rug, {"colors": [(0.35, 0.05, 0.05), (0.08, 0.1, 0.22), (0.7, 0.6, 0.45), (0.5, 0.12, 0.08),
                                       (0.75, 0.68, 0.55)], "scale": 0.35}, "Carpet"),
    "Rug_Jute": (k_rug, {"colors": [(0.55, 0.45, 0.3), (0.45, 0.36, 0.23), (0.6, 0.5, 0.35)], "scale": 12.0,
                         "kind": "stripe"}, "Fabric"),
    "Rug_Grey": (k_rug, {"colors": [(0.35, 0.35, 0.36), (0.7, 0.69, 0.66), (0.3, 0.3, 0.31)], "scale": 0.8,
                         "kind": "diamond"}, "Carpet"),
    "Rug_Blue": (k_rug, {"colors": [(0.08, 0.14, 0.28), (0.72, 0.68, 0.6), (0.15, 0.25, 0.4), (0.5, 0.45, 0.35)],
                         "scale": 0.45}, "Carpet"),
    "Rug_Kid": (k_rug, {"colors": [(0.9, 0.55, 0.2), (0.25, 0.55, 0.6), (0.9, 0.85, 0.7)], "scale": 0.6,
                        "kind": "diamond"}, "Carpet"),
    "Curtain_Linen": (k_fabric, {"rgb": (0.82, 0.79, 0.72), "sheen": 0.3}, "Fabric"),
    "Curtain_Navy": (k_fabric, {"rgb": (0.08, 0.12, 0.22), "sheen": 0.5}, "Fabric"),
    "Curtain_Sage": (k_fabric, {"rgb": (0.4, 0.48, 0.38)}, "Fabric"),
    "Shower_Curtain": (k_fabric, {"rgb": (0.85, 0.85, 0.83), "pattern": "stripe"}, "Fabric"),
    "Lampshade": (k_shade, {"rgb": (0.92, 0.88, 0.78)}, "Fabric"),
    "Bulb": (k_emit, {"rgb": (1.0, 0.82, 0.6), "strength": 25.0}, "Neon"),
    "Bulb_Cool": (k_emit, {"rgb": (1.0, 0.92, 0.82), "strength": 18.0}, "Neon"),
    "Glow_Strip": (k_emit, {"rgb": (1.0, 0.85, 0.65), "strength": 8.0}, "Neon"),
    "Frosted_Globe": (k_emit, {"rgb": (1.0, 0.9, 0.75), "strength": 6.0}, "Neon"),
    "Flame": (k_flame, {}, "Neon"),
    "Ember": (k_ember, {}, "CrackedLava"),
    "Soot": (k_brick, {"rgb": (0.05, 0.04, 0.035), "mortar": (0.08, 0.07, 0.06), "w": 1.0, "h": 0.4}, "Brick"),
    "Firebrick": (k_brick, {"rgb": (0.25, 0.12, 0.07), "mortar": (0.12, 0.1, 0.08), "w": 1.0, "h": 0.4}, "Brick"),
    "Log_End": (k_wood, {"light": (0.55, 0.4, 0.25), "dark": (0.3, 0.18, 0.08)}, "Wood"),
    "Water": (k_water, {}, "Glass"),
    "Paper": (k_plastic, {"rgb": (0.88, 0.86, 0.8), "rough": 0.9}, "SmoothPlastic"),
    "Book_1": (k_plastic, {"rgb": (0.35, 0.05, 0.05), "rough": 0.6}, "SmoothPlastic"),
    "Book_2": (k_plastic, {"rgb": (0.05, 0.12, 0.28), "rough": 0.6}, "SmoothPlastic"),
    "Book_3": (k_plastic, {"rgb": (0.6, 0.45, 0.12), "rough": 0.6}, "SmoothPlastic"),
    "Book_4": (k_plastic, {"rgb": (0.08, 0.22, 0.12), "rough": 0.6}, "SmoothPlastic"),
    "Book_5": (k_plastic, {"rgb": (0.75, 0.72, 0.65), "rough": 0.6}, "SmoothPlastic"),
    "Book_6": (k_plastic, {"rgb": (0.1, 0.1, 0.1), "rough": 0.6}, "SmoothPlastic"),
    "Art_Landscape": (k_art, {"palette": [(0.12, 0.2, 0.08), (0.35, 0.4, 0.15), (0.55, 0.5, 0.35),
                                          (0.55, 0.65, 0.75), (0.75, 0.82, 0.9)], "kind": "landscape"}, "Fabric"),
    "Art_Abstract": (k_art, {"palette": [(0.75, 0.35, 0.15), (0.9, 0.8, 0.6), (0.1, 0.2, 0.3), (0.6, 0.65, 0.6)]},
                     "Fabric"),
    "Art_Sea": (k_art, {"palette": [(0.05, 0.15, 0.3), (0.2, 0.45, 0.6), (0.85, 0.85, 0.8), (0.4, 0.6, 0.7)],
                        "kind": "waves"}, "Fabric"),
    "Art_Warm": (k_art, {"palette": [(0.55, 0.2, 0.1), (0.85, 0.6, 0.3), (0.95, 0.9, 0.8), (0.3, 0.15, 0.1)]},
                 "Fabric"),
    "Leaf_Plant": (k_leaf, {"rgb": (0.05, 0.2, 0.04)}, "LeafyGrass"),
    "Leaf_Light": (k_leaf, {"rgb": (0.12, 0.3, 0.06)}, "LeafyGrass"),
    "Pot_Ceramic": (k_porcelain, {"rgb": (0.85, 0.84, 0.8)}, "SmoothPlastic"),
    "Pot_Terracotta": (k_brick, {"rgb": (0.55, 0.25, 0.13), "mortar": (0.55, 0.25, 0.13), "w": 50.0, "h": 50.0},
                       "Brick"),
    "Soil": (k_mulch, {}, "Ground"),
    "Fruit_Red": (k_plastic, {"rgb": (0.5, 0.03, 0.02), "rough": 0.25, "coat": 0.5}, "SmoothPlastic"),
    "Fruit_Yellow": (k_plastic, {"rgb": (0.85, 0.6, 0.08), "rough": 0.35}, "SmoothPlastic"),
    "Fruit_Green": (k_plastic, {"rgb": (0.25, 0.45, 0.05), "rough": 0.3, "coat": 0.4}, "SmoothPlastic"),
    "Toy_Red": (k_plastic, {"rgb": (0.6, 0.04, 0.03), "rough": 0.3}, "Plastic"),
    "Toy_Yellow": (k_plastic, {"rgb": (0.9, 0.65, 0.05), "rough": 0.3}, "Plastic"),
    "Toy_Blue": (k_plastic, {"rgb": (0.05, 0.2, 0.6), "rough": 0.3}, "Plastic"),
    "Plush": (k_carpet, {"rgb": (0.45, 0.28, 0.15), "scale": 120.0, "strength": 0.6}, "Fabric"),
    "Rubber": (k_plastic, {"rgb": (0.02, 0.02, 0.02), "rough": 0.8}, "Rubber"),
}


def get(name):
    if name in _CACHE:
        return _CACHE[name]
    fn, kw, rbx = SPEC[name]
    m = bpy.data.materials.new("HB_" + name)
    g = G(m)
    fn(g, **kw)
    rgb = kw.get("rgb") or kw.get("light") or kw.get("base") or (kw.get("colors") or [(0.7, 0.7, 0.7)])[0]
    m.diffuse_color = (*rgb, 1.0)
    if fn in (k_glass,):
        m.diffuse_color = (0.6, 0.7, 0.75, 0.4)
    ROBLOX[name] = {"material": rbx, "color": [round(c ** (1 / 2.2) * 255) for c in rgb]}
    _CACHE[name] = m
    return m
