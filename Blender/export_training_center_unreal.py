"""
Export the astronaut training center for Unreal Engine 5 (safe to rerun; deterministic).

  blender -b --factory-startup --python Blender/export_training_center_unreal.py
  (or: python Blender/export_training_center_unreal.py with the `bpy` module installed)

Writes Imports/TrainingCenter/:
  TC_<Layer>.fbx   Shell (walls, floors, doors, windows), Roof (roof slabs, ceilings, fixtures),
                   Dome, Equipment, Furniture, Signs - one mesh per object, vertices in absolute
                   building space (metres), box UVs (1 UV = 1 m) for tiling materials
  layout.json      object centres (for the importer's axis/unit check), the room lights, a
                   PlayerStart on the plaza facing the dome
Import it with Tools/import_training_center.py.
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

from house import core, mats  # noqa: E402
from training_center import tcmats  # noqa: E402,F401
from training_center import dome, equipment, plan  # noqa: E402
from training_center.signs import make_signs  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "Imports", "TrainingCenter")


def export_material(name, cache={}):
    if name in cache:
        return cache[name]
    m = bpy.data.materials.new("M_" + name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    if name in mats.SPEC:
        src = mats.get(name)
        fn, kw, _ = mats.SPEC[name]
        b.inputs["Base Color"].default_value = tuple(src.diffuse_color)
        b.inputs["Roughness"].default_value = kw.get("rough", 0.6)
        if fn is mats.k_metal:
            b.inputs["Metallic"].default_value = kw.get("metallic", 1.0)
        if fn is mats.k_glass:
            b.inputs["Base Color"].default_value = (0.8, 0.9, 0.95, 1.0)
            b.inputs["Alpha"].default_value = 0.25
        if fn is mats.k_emit:
            b.inputs["Emission Color"].default_value = tuple(src.diffuse_color)
            b.inputs["Emission Strength"].default_value = 5.0
    cache[name] = m
    return m


def box_uv(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co[a], lp.vert.co[b])
    bm.to_mesh(me)
    bm.free()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    grid = plan.rasterise()
    runs = plan.boundaries(grid)
    ops = plan.plan_openings(runs)
    plan.build_walls(runs, ops)
    plan.build_floors_roofs()
    dome.build_dome(plan.BY_ID["Lobby"])
    equipment.build()
    coll = bpy.data.collections.new("BUILD")
    scene.collection.children.link(coll)
    src = [(pc.layer, pc.finish(coll, None, mats.get)) for pc in core.PIECES]
    src += [("Signs", ob) for ob in make_signs(coll)]

    dg = bpy.context.evaluated_depsgraph_get()
    out_coll = bpy.data.collections.new("EXPORT")
    scene.collection.children.link(out_coll)
    os.makedirs(OUT, exist_ok=True)
    layout = {"metres_per_unit": 1.0, "objects": [], "doors": [], "lights": []}
    per_layer = {}
    for layer, ob in src:
        if ob.type != "MESH":
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
        me.transform(ob.matrix_world)
        if not me.polygons:
            continue
        name = ob.name
        ob.name = "SRC_" + name
        box_uv(me)
        for i, m in enumerate(me.materials):
            if m is not None:
                me.materials[i] = export_material(m.name[3:] if m.name.startswith("HB_") else m.name)
        eo = bpy.data.objects.new(name, me)
        out_coll.objects.link(eo)
        per_layer.setdefault(layer, []).append(eo)
        lo = Vector([min(v.co[k] for v in me.vertices) for k in range(3)])
        hi = Vector([max(v.co[k] for v in me.vertices) for k in range(3)])
        layout["objects"].append({"name": name, "layer": layer, "center": [round(c, 4) for c in (lo + hi) / 2],
                                  "size": [round(c, 4) for c in hi - lo]})
    for s, loc, sx, sy, power in plan.LIGHTS:
        layout["lights"].append({"type": "AREA", "room": s.id, "owner": s.id, "position": [round(c, 3) for c in loc],
                                 "color": [1.0, 0.97, 0.92], "blender_watts": power, "spot_deg": 0.0,
                                 "size_m": [round(sx, 2), round(sy, 2)]})
    layout["player_start"] = {"position": [0.0, -140.0, 0.1], "look_at": [0.0, -96.0, 1.6]}
    for layer, obs in per_layer.items():
        bpy.ops.object.select_all(action="DESELECT")
        for eo in obs:
            eo.select_set(True)
        path = os.path.join(OUT, f"TC_{layer}.fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_NONE", use_mesh_modifiers=False,
                                 mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP", embed_textures=False)
        tris = sum(sum(len(p.vertices) - 2 for p in eo.data.polygons) for eo in obs)
        print(f"[ue] {os.path.relpath(path, ROOT)}: {len(obs)} meshes, {tris} tris, "
              f"{os.path.getsize(path) / 1e6:.1f} MB")
    with open(os.path.join(OUT, "layout.json"), "w") as f:
        json.dump(layout, f, indent=1)
    big = [(o["name"], o["layer"]) for o in layout["objects"]]
    print(f"[ue] layout.json: {len(big)} objects, {len(layout['lights'])} lights")
    _ = math


main()
