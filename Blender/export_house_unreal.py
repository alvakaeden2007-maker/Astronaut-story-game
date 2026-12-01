"""
Export the furnished house for Unreal Engine 5 (safe to rerun; deterministic).

  blender -b --factory-startup --python Blender/export_house_unreal.py
  (or: python Blender/export_house_unreal.py with the `bpy` module installed)

Builds the house from Blender/house/ (no renders) and writes, to Imports/House/:
  House_<Layer>.fbx    one file per layer (Ground, GroundFurniture, Upper, UpperFurniture, Roof,
                       Garage, Yard). Every object is its own mesh with its vertices in absolute
                       house space (metres: 1 stud = 0.28 m), so Unreal assembles the house just by
                       placing every mesh at the origin. Box-projected UVs (1 UV = 1 m) so tiling
                       materials (e.g. from Fab) can be swapped in; doors are exported closed.
  layout.json          per object: layer, kind, room, bounding-box centre; per door: hinge, the
                       open swing; every light: type, position, colour, power. The Unreal import
                       script (Tools/import_level.py) works out the axis/unit
                       conversion itself by comparing these centres with the imported meshes.

Materials are exported as plain colour + roughness (M_<name>): the procedural Blender shading does
not survive FBX. Swap in real materials in Unreal (see README.md).
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from house import core, mats, rooms, shell, yard  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "Imports", "House")
STUD = 0.28  # metres per stud
LAYERS = [n for n in core.EXPORT_LAYERS]


def export_material(name, cache={}):
    """A plain Principled material carrying the base colour / roughness / metal of the original."""
    if name in cache:
        return cache[name]
    src = mats.get(name)
    m = bpy.data.materials.new("M_" + name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = tuple(src.diffuse_color)
    fn, kw, _ = mats.SPEC[name]
    b.inputs["Roughness"].default_value = kw.get("rough", 0.6)
    if fn is mats.k_metal:
        b.inputs["Metallic"].default_value = kw.get("metallic", 1.0)
    if fn is mats.k_glass:
        b.inputs["Base Color"].default_value = (0.8, 0.9, 0.95, 1.0)
        b.inputs["Alpha"].default_value = 0.25
    if fn in (mats.k_emit, mats.k_flame):
        b.inputs["Emission Color"].default_value = tuple(src.diffuse_color)
        b.inputs["Emission Strength"].default_value = 5.0
    cache[name] = m
    return m


def box_uv(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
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
    shell.build_shell()
    rooms.furnish()
    yard.build_yard()

    coll = bpy.data.collections.new("BUILD")
    scene.collection.children.link(coll)
    doors = {d["name"]: d for d in shell.DOORS}
    built = []
    for piece in core.PIECES:
        if piece.layer not in LAYERS:
            continue
        if piece.name in doors and not doors[piece.name]["pocket"]:
            piece.rot = math.radians(doors[piece.name]["closed_rot_deg"])  # export closed
        ob = piece.finish(coll, None, mats.get)
        built.append((piece, ob))
    print(f"[ue] built {len(built)} objects")

    dg = bpy.context.evaluated_depsgraph_get()
    os.makedirs(OUT, exist_ok=True)
    out_coll = bpy.data.collections.new("EXPORT")
    scene.collection.children.link(out_coll)
    layout = {"metres_per_stud": STUD, "objects": [], "doors": [], "lights": []}
    per_layer = {n: [] for n in LAYERS}
    scale = Matrix.Diagonal((STUD, STUD, STUD, 1.0))
    for piece, ob in built:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
        ob.name = "SRC_" + piece.name  # free the name for the exported object
        me.transform(scale @ ob.matrix_world)  # absolute house space, metres
        if not me.polygons:
            continue
        box_uv(me)
        for i, m in enumerate(me.materials):
            me.materials[i] = export_material(m.name[3:])
        eo = bpy.data.objects.new(piece.name, me)
        out_coll.objects.link(eo)
        per_layer[piece.layer].append(eo)
        lo = Vector([min(v.co[k] for v in me.vertices) for k in range(3)])
        hi = Vector([max(v.co[k] for v in me.vertices) for k in range(3)])
        layout["objects"].append({"name": piece.name, "layer": piece.layer, "kind": piece.kind, "room": piece.room,
                                  "center": [round(c, 4) for c in (lo + hi) / 2], "size": [round(c, 4) for c in hi - lo]})
        if piece.name in doors:
            d = doors[piece.name]
            h = Vector(d["hinge"]) * STUD
            centre = (lo + hi) / 2
            v = centre - h
            v.z = 0.0
            ang = 0.0 if d["pocket"] else math.radians(90.0 * d["open_dir"])
            opened = h + Matrix.Rotation(ang, 3, "Z") @ v
            layout["doors"].append({"name": piece.name, "hinge": [round(c, 4) for c in h],
                                    "closed_point": [round(c, 4) for c in h + v],
                                    "open_point": [round(c, 4) for c in opened], "pocket": d["pocket"],
                                    "room": d["room"]})
    for li in core.LIGHTS:
        layout["lights"].append({"type": li["type"], "room": li["room"], "owner": li["owner"],
                                 "position": [round(c * STUD, 4) for c in li["pos"]],
                                 "color": [round(c, 3) for c in li["color"]], "blender_watts": li["energy"],
                                 "spot_deg": round(math.degrees(li.get("spot", 0.0)), 1),
                                 "size_m": [round(s * STUD, 3) for s in li.get("size", (0, 0))]})
    sp = Vector((1.0, -34.0, 0.3)) * STUD  # on the front walk, facing the house
    layout["player_start"] = {"position": [round(c, 4) for c in sp], "look_at": [0.0, 0.0, 1.6]}

    for layer, obs in per_layer.items():
        bpy.ops.object.select_all(action="DESELECT")
        for eo in obs:
            eo.select_set(True)
        path = os.path.join(OUT, f"House_{layer}.fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_NONE", use_mesh_modifiers=False,
                                 mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP", embed_textures=False,
                                 bake_space_transform=False)
        mb = os.path.getsize(path) / 1e6
        tris = sum(sum(len(p.vertices) - 2 for p in eo.data.polygons) for eo in obs)
        print(f"[ue] {os.path.relpath(path, ROOT)}: {len(obs)} meshes, {tris} tris, {mb:.1f} MB")
    with open(os.path.join(OUT, "layout.json"), "w") as f:
        json.dump(layout, f, indent=1)
    print(f"[ue] layout.json: {len(layout['objects'])} objects, {len(layout['doors'])} doors, "
          f"{len(layout['lights'])} lights")


main()
