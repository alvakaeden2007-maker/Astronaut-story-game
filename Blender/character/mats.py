"""Character materials (Cycles, procedural). Scale: metres."""

import bpy

from house.mats import G, _scale


def _new(name):
    m = bpy.data.materials.new("CH_" + name)
    return m, G(m)


def skin(tone=(0.56, 0.33, 0.21)):
    """Sun-tanned light skin: warm base with mottling, sun-flushed nose/cheeks/ears, lips, a faint
    beard shadow, creases darkened by ambient occlusion, pores + micro-relief, varied shine."""
    m, g = _new("Skin")
    v = g.coord()
    tint = g.node("ShaderNodeAttribute", attribute_name="tint", attribute_type="GEOMETRY")
    flush = g.sep(tint.outputs["Vector"], 0)
    lips = g.sep(tint.outputs["Vector"], 1)
    beard = g.sep(tint.outputs["Vector"], 2)
    mottle = g.noise(v, 14.0, 5, 0.6)
    big = g.noise(v, 2.5, 3, 0.5)
    col = g.ramp(mottle, [(0.25, _scale(tone, 0.9)), (0.5, tone), (0.78, (tone[0] * 1.04, tone[1] * 0.95, tone[2] * 0.9))])
    col = g.mix(g.math("MULTIPLY", big, 0.25), col, (tone[0] * 0.92, tone[1] * 0.86, tone[2] * 0.8))
    freck = g.voronoi(v, 380.0)
    col = g.mix(g.math("MULTIPLY", g.math("LESS_THAN", freck, 0.07), 0.18), col, (0.4, 0.2, 0.1))
    col = g.mix(g.math("MULTIPLY", flush, 0.45), col, (0.58, 0.26, 0.16))
    col = g.mix(g.math("MULTIPLY", lips, 0.7), col, (0.44, 0.2, 0.16))
    stub = g.math("MULTIPLY", beard, g.vramp(g.noise(v, 1100.0, 1, 0.5), [(0.4, 0.35), (0.6, 0.7)]))
    col = g.mix(g.math("MULTIPLY", stub, 0.6), col, (0.27, 0.2, 0.15))
    t2 = g.node("ShaderNodeAttribute", attribute_name="tint2", attribute_type="GEOMETRY")
    col = g.mix(g.math("MULTIPLY", g.sep(t2.outputs["Vector"], 0), 0.35), col, (0.36, 0.2, 0.15))
    col = g.mix(g.math("MULTIPLY", g.sep(t2.outputs["Vector"], 1), 0.3), col, (0.5, 0.24, 0.18))
    sc = g.node("ShaderNodeAttribute", attribute_name="scalp", attribute_type="GEOMETRY")
    dens = g.sep(sc.outputs["Vector"], 0)
    dots = g.math("LESS_THAN", g.voronoi(v, 2600.0), g.math("MULTIPLY", dens, 0.38))
    col = g.mix(g.math("MULTIPLY", dens, 0.35), col, (0.5, 0.42, 0.3))  # scalp shows less as the hair thickens
    col = g.mix(g.math("MULTIPLY", dots, 0.85), col, (0.42, 0.35, 0.22))  # buzzed ash-blond specks
    ao = g.node("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.035
    col = g.mix(g.vramp(ao.outputs["AO"], [(0.0, 0.55), (1.0, 0.0)]), col, (tone[0] * 0.55, tone[1] * 0.38, tone[2] * 0.3))
    pores = g.voronoi(v, 1100.0, feature="F1")
    fine = g.noise(v, 3200.0, 2, 0.6)
    lines = g.noise(g.mapping(v, (1.0, 1.0, 5.0)), 90.0, 3, 0.6)
    height = g.math("ADD", g.math("MULTIPLY", pores, 0.7), g.math("ADD", g.math("MULTIPLY", fine, 0.35),
                                                                   g.math("MULTIPLY", lines, 0.2)))
    nrm = g.bump(height, 0.3, 0.00035)
    sheen = g.noise(v, 9.0, 3)
    rough = g.math("ADD", g.vramp(sheen, [(0.3, 0.42), (0.7, 0.6)]), g.math("MULTIPLY", lips, -0.12))
    rough = g.math("ADD", rough, g.math("MULTIPLY", flush, -0.05))
    g.bsdf({"Base Color": col, "Roughness": rough, "Normal": nrm, "Subsurface Weight": 0.3,
            "Subsurface Radius": (1.0, 0.38, 0.2), "Subsurface Scale": 0.006, "Specular IOR Level": 0.42,
            "Coat Weight": 0.04, "Coat Roughness": 0.35})
    return m


def sclera():
    """Off-white with faint veins, pinker toward the corners, shadowed where the lids overhang."""
    m, g = _new("Sclera")
    v = g.coord()
    at = g.node("ShaderNodeAttribute", attribute_name="iris", attribute_type="GEOMETRY")
    r = g.sep(at.outputs["Vector"], 0)
    veins = g.vramp(g.wave(g.mapping(v, (300, 300, 300)), 1.0, distortion=8, detail=4), [(0.0, 0.0), (0.1, 1.0)])
    col = g.ramp(g.math("DIVIDE", r, 3.0), [(0.33, (0.78, 0.74, 0.7)), (0.85, (0.62, 0.46, 0.42))])
    col = g.mix(g.math("MULTIPLY", g.math("SUBTRACT", 1.0, veins), 0.1), col, (0.7, 0.3, 0.28))
    ao = g.node("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.008
    col = g.mix(g.vramp(ao.outputs["AO"], [(0.0, 0.85), (1.0, 0.0)]), col, (0.12, 0.08, 0.07))
    g.bsdf({"Base Color": col, "Roughness": 0.2, "Subsurface Weight": 0.2, "Subsurface Radius": (1, 0.5, 0.4),
            "Subsurface Scale": 0.002})
    return m


def iris(color=(0.2, 0.36, 0.5)):
    """Ice-blue iris: radial fibres, a dark limbal ring, a warm collarette round the pupil,
    shadowed under the upper lid."""
    m, g = _new("Iris")
    v = g.coord()
    at = g.node("ShaderNodeAttribute", attribute_name="iris", attribute_type="GEOMETRY")
    r = g.sep(at.outputs["Vector"], 0)
    ang = g.sep(at.outputs["Vector"], 1)
    comb = g.node("ShaderNodeCombineXYZ")
    g.link(g.math("MULTIPLY", ang, 90.0), comb.inputs[0])
    g.link(g.math("MULTIPLY", r, 3.0), comb.inputs[1])
    fib = g.noise(comb.outputs[0], 1.0, 6, 0.7)
    col = g.ramp(g.math("ADD", g.math("MULTIPLY", fib, 0.35), r),
                 [(0.25, (0.38, 0.3, 0.14)), (0.42, (0.3, 0.38, 0.4)), (0.6, color), (0.85, _scale(color, 0.8)),
                  (0.98, (0.04, 0.06, 0.08))])
    ao = g.node("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.008
    col = g.mix(g.vramp(ao.outputs["AO"], [(0.0, 0.8), (1.0, 0.0)]), col, (0.02, 0.03, 0.04))
    g.bsdf({"Base Color": col, "Roughness": 0.35, "Normal": g.bump(fib, 0.4, 0.0003)})
    return m


def simple(name, rgb, rough=0.5, **extra):
    m, g = _new(name)
    vals = {"Base Color": rgb, "Roughness": rough}
    vals.update(extra)
    g.bsdf(vals)
    return m


def cornea():
    m, g = _new("Cornea")
    b = g.bsdf({"Base Color": (1, 1, 1), "Roughness": 0.0, "Transmission Weight": 1.0, "IOR": 1.376}, connect=False)
    lp = g.node("ShaderNodeLightPath")
    tr = g.node("ShaderNodeBsdfTransparent")
    mx = g.node("ShaderNodeMixShader")
    g.link(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    g.link(b.outputs[0], mx.inputs[1])
    g.link(tr.outputs[0], mx.inputs[2])
    g.link(mx.outputs[0], g.out.inputs["Surface"])
    return m


def cotton(rgb=(0.018, 0.018, 0.02)):
    m, g = _new("Cotton")
    v = g.coord()
    knit = g.math("MULTIPLY", g.wave(v, 1400.0, direction="X", profile="SIN"), g.wave(v, 1100.0, direction="Z"))
    heather = g.noise(g.mapping(v, (1, 1, 6)), 260.0, 2, 0.7)
    col = g.ramp(heather, [(0.3, _scale(rgb, 0.8)), (0.6, rgb), (0.85, _scale(rgb, 1.6))])
    g.bsdf({"Base Color": col, "Roughness": 0.95, "Normal": g.bump(g.math("ADD", knit, g.math("MULTIPLY", heather, 0.3)),
                                                                     0.25, 0.0006), "Sheen Weight": 0.25,
            "Sheen Roughness": 0.4, "Sheen Tint": col, "Specular IOR Level": 0.2})
    return m


def denim(rgb=(0.06, 0.12, 0.24)):
    m, g = _new("Denim")
    v = g.coord()
    twill = g.wave(g.mapping(v, (1, 1, 1), (0, 0.7, 0)), 900.0, direction="X", profile="SAW")
    slub = g.noise(g.mapping(v, (1, 1, 8)), 120.0, 3, 0.6)
    fade = g.noise(v, 6.0, 3)
    col = g.ramp(g.math("ADD", g.math("MULTIPLY", twill, 0.35), g.math("MULTIPLY", slub, 0.65)),
                 [(0.2, _scale(rgb, 0.7)), (0.6, rgb), (0.9, (0.3, 0.38, 0.5))])
    col = g.mix(g.vramp(fade, [(0.55, 0.0), (0.8, 0.25)]), col, (0.2, 0.27, 0.38))
    g.bsdf({"Base Color": col, "Roughness": 0.9, "Normal": g.bump(g.math("ADD", twill, slub), 0.3, 0.0006),
            "Sheen Weight": 0.15, "Sheen Tint": col, "Specular IOR Level": 0.25})
    return m


def rib(rgb=(0.02, 0.02, 0.022)):
    m, g = _new("Rib")
    v = g.coord()
    ribs = g.wave(g.mapping(v, (1, 1, 1)), 700.0, direction="X", profile="SIN")
    ribs2 = g.wave(g.mapping(v, (1, 1, 1)), 700.0, direction="Y", profile="SIN")
    g.bsdf({"Base Color": rgb, "Roughness": 0.92, "Normal": g.bump(g.math("MULTIPLY", ribs, ribs2), 0.35, 0.0006),
            "Sheen Weight": 0.25, "Sheen Tint": rgb})
    return m


def denim_band(rgb=(0.06, 0.12, 0.24)):
    """Denim with a double row of tan topstitching."""
    m, g = _new("DenimBand")
    v = g.coord()
    twill = g.wave(g.mapping(v, (1, 1, 1), (0, 0.7, 0)), 900.0, direction="X", profile="SAW")
    stitch = g.math("GREATER_THAN", g.wave(v, 260.0, direction="Z", profile="SAW"), 0.55)
    dash = g.math("GREATER_THAN", g.wave(v, 900.0, direction="X", profile="SAW"), 0.4)
    col = g.mix(g.math("MULTIPLY", stitch, dash), _scale(rgb, 1.1), (0.55, 0.36, 0.12))
    g.bsdf({"Base Color": col, "Roughness": 0.85, "Normal": g.bump(g.math("ADD", twill, stitch), 0.35, 0.0006)})
    return m


def flannel():
    """Brushed cotton flannel tartan: olive ground, wide black bands both ways (they multiply where
    they cross), thin sand overcheck lines; ~16 cm repeat."""
    m, g = _new("Flannel")
    v = g.coord()
    sx = g.wave(v, 6.0, direction="X", profile="SAW")
    sz = g.wave(v, 6.0, direction="Z", profile="SAW")
    base = (0.12, 0.14, 0.075)
    bx = g.math("MULTIPLY", g.math("LESS_THAN", sx, 0.36), 0.62)
    bz = g.math("MULTIPLY", g.math("LESS_THAN", sz, 0.36), 0.62)
    col = g.mix(bx, base, _scale(base, 0.25))
    col = g.mix(bz, col, _scale(base, 0.15))
    thin = g.math("ADD", g.math("MULTIPLY", g.math("GREATER_THAN", sx, 0.62), g.math("LESS_THAN", sx, 0.655)),
                  g.math("MULTIPLY", g.math("GREATER_THAN", sz, 0.62), g.math("LESS_THAN", sz, 0.655)))
    col = g.mix(g.math("MULTIPLY", g.math("MINIMUM", thin, 1.0), 0.75), col, (0.48, 0.4, 0.26))
    mid = g.math("ADD", g.math("MULTIPLY", g.math("GREATER_THAN", sx, 0.8), g.math("LESS_THAN", sx, 0.88)),
                 g.math("MULTIPLY", g.math("GREATER_THAN", sz, 0.8), g.math("LESS_THAN", sz, 0.88)))
    col = g.mix(g.math("MULTIPLY", g.math("MINIMUM", mid, 1.0), 0.5), col, (0.04, 0.05, 0.03))
    weave = g.math("MULTIPLY", g.wave(v, 1500.0, direction="X"), g.wave(v, 1500.0, direction="Z"))
    fuzz = g.noise(v, 900.0, 2, 0.7)
    g.bsdf({"Base Color": col, "Roughness": 0.97, "Normal": g.bump(g.math("ADD", weave, fuzz), 0.25, 0.0006),
            "Sheen Weight": 0.45, "Sheen Roughness": 0.5, "Sheen Tint": col})
    return m


def print_ink():
    """Cracked off-white plastisol print."""
    m, g = _new("Print")
    v = g.coord()
    crack = g.voronoi(v, 700.0, feature="DISTANCE_TO_EDGE")
    worn = g.noise(v, 120.0, 3)
    col = g.mix(g.math("MULTIPLY", g.math("LESS_THAN", crack, 0.03), 0.8), (0.82, 0.8, 0.74), (0.02, 0.02, 0.022))
    col = g.mix(g.vramp(worn, [(0.55, 0.0), (0.8, 0.35)]), col, (0.3, 0.3, 0.3))
    g.bsdf({"Base Color": col, "Roughness": 0.6, "Normal": g.bump(crack, 0.2, 0.0004)})
    return m


def leather(rgb=(0.09, 0.05, 0.03)):
    m, g = _new("Leather")
    v = g.coord()
    grain = g.voronoi(v, 700.0, feature="SMOOTH_F1")
    g.bsdf({"Base Color": rgb, "Roughness": 0.45, "Normal": g.bump(grain, 0.2, 0.0003), "Coat Weight": 0.25})
    return m


def shoe_upper():
    m, g = _new("ShoeUpper")
    v = g.coord()
    grain = g.voronoi(v, 900.0, feature="SMOOTH_F1")
    perf = g.math("LESS_THAN", g.voronoi(g.mapping(v, (1, 1, 1)), 260.0, rand=0.0), 0.12)
    col = g.mix(g.math("MULTIPLY", perf, 0.5), (0.9, 0.9, 0.88), (0.6, 0.6, 0.58))
    g.bsdf({"Base Color": col, "Roughness": 0.4, "Normal": g.bump(grain, 0.15, 0.0003), "Coat Weight": 0.2})
    return m


def hair_cap(rgb=(0.36, 0.29, 0.18), fade=True):
    """Hair base under the strands; with fade=True its alpha follows the 'fade' attribute so the
    edge dissolves into the skin instead of ending in a seam."""
    m, g = _new("HairCap" if fade else "Brow")
    v = g.coord()
    strands = g.noise(g.mapping(v, (900, 60, 900)), 1.0, 3, 0.7)
    col = g.ramp(strands, [(0.3, _scale(rgb, 0.65)), (0.7, _scale(rgb, 1.35))])
    b = g.bsdf({"Base Color": col, "Roughness": 0.5, "Normal": g.bump(strands, 0.5, 0.0006),
                "Specular IOR Level": 0.5}, connect=not fade)
    if fade:
        at = g.node("ShaderNodeAttribute", attribute_name="fade", attribute_type="GEOMETRY")
        tr = g.node("ShaderNodeBsdfTransparent")
        mx = g.node("ShaderNodeMixShader")
        speck = g.voronoi(v, 1800.0)
        fac = g.math("MULTIPLY", g.sep(at.outputs["Vector"], 0), g.math("ADD", 0.35, g.math("MULTIPLY", speck, 1.2)))
        g.link(g.math("MINIMUM", fac, 1.0), mx.inputs[0])
        g.link(tr.outputs[0], mx.inputs[1])
        g.link(b.outputs[0], mx.inputs[2])
        g.link(mx.outputs[0], g.out.inputs["Surface"])
        m.blend_method = "HASHED" if hasattr(m, "blend_method") else None
    return m


def hair_strands(melanin=0.3):
    m = bpy.data.materials.new("CH_HairStrands")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    try:
        h.parametrization = "MELANIN"
    except (AttributeError, TypeError):
        pass
    for k, val in (("Melanin", melanin), ("Melanin Redness", 0.2), ("Roughness", 0.3), ("Radial Roughness", 0.45),
                   ("Random Color", 0.25), ("Random Roughness", 0.15), ("Coat", 0.05)):
        if k in h.inputs:
            h.inputs[k].default_value = val
    nt.links.new(h.outputs[0], out.inputs["Surface"])
    return m


def all_materials():
    return {
        "Skin": skin(), "Sclera": sclera(), "Iris": iris(), "Pupil": simple("Pupil", (0.005, 0.005, 0.005), 0.2),
        "Cornea": cornea(), "Cotton": cotton(), "Rib": rib(), "Denim": denim(), "DenimBand": denim_band(),
        "Leather": leather(), "Flannel": flannel(), "Print": print_ink(),
        "Button": simple("Button", (0.05, 0.04, 0.03), 0.3, **{"Coat Weight": 0.5}),
        "Thread": simple("Thread", (0.75, 0.74, 0.7), 0.9),
        "WatchBand": leather((0.03, 0.02, 0.015)), "Cord": simple("Cord", (0.02, 0.02, 0.02), 0.7),
        "Steel": simple("Steel", (0.75, 0.75, 0.77), 0.18, **{"Metallic": 1.0}),
        "Silver": simple("Silver", (0.85, 0.85, 0.87), 0.12, **{"Metallic": 1.0}),
        "Dial": simple("Dial", (0.02, 0.03, 0.05), 0.05, **{"Coat Weight": 1.0}),
        "Metal": simple("Metal", (0.7, 0.7, 0.72), 0.25, **{"Metallic": 1.0}),
        "ShoeUpper": shoe_upper(), "ShoeSole": simple("ShoeSole", (0.85, 0.84, 0.8), 0.7),
        "Laces": simple("Laces", (0.92, 0.92, 0.9), 0.8, **{"Sheen Weight": 0.4}),
        "HairCap": hair_cap(), "HairStrands": hair_strands(), "BrowStrands": hair_strands(0.18),
        "Brow": hair_cap((0.26, 0.19, 0.11), fade=False), "Lash": simple("Lash", (0.02, 0.015, 0.012), 0.5),
        "MouthInside": simple("MouthInside", (0.06, 0.015, 0.015), 0.6),
    }


ROBLOX = {"Skin": "SmoothPlastic", "Cotton": "Fabric", "Denim": "Fabric", "Leather": "Leather",
          "ShoeUpper": "Leather", "ShoeSole": "Rubber", "HairCap": "Fabric", "Brow": "Fabric"}
