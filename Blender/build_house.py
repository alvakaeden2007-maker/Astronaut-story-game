"""
Furnished two-storey suburban house (safe to rerun: starts from an empty scene; deterministic).

  blender -b --factory-startup --python Blender/build_house.py -- [options]
  (or: python Blender/build_house.py -- ... with the `bpy` module installed)

Options:
  --no-export          skip the FBX + manifest
  --no-render          skip the preview renders
  --views a,b          only these renders (see VIEWS below)
  --samples N          Cycles samples (default 64)
  --res WxH            render size (default 1600x1000)
  --check              only build + run the walkability check (no export, no renders, no .blend)

The model lives in Blender/house/:
  core.py       dimensions, room plan, mesh toolkit (Piece: boxes with bevels, soft cushions,
                lathed/turned shapes, swept tubes, draped sheets, hollow basins, noisy lumps)
  mats.py       procedural PBR materials (wood grain + planks, fabric weave, tile, marble, brick,
                shingles, siding, foliage, fire...) and their Roblox material mapping
  shell.py      walls, windows, doors (hinged, separate objects), stairs, roof, porch, garage
  fixtures.py   lamps, pendants, chandelier, ceiling fans, cans, lanterns (+ real lights)
  furniture.py  furniture and decor          rooms.py   the room layouts
  yard.py       landscaping and the preview lot

Outputs:
  Art/house/house.blend                 everything + lights + cameras
  Art/house/export/HOUSE_Basic.fbx      house, furniture, fixtures, doors, yard (no lot, no lights)
  Art/house/manifest.json               objects, doors (hinge + swing), lights, Roblox materials
  Docs/house/*.png                  exterior (day + dusk), floor cutaways, room interiors
  Docs/house/walkability_*.png      walk plan per floor (house/clearance.py): green = walkable
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

from house import clearance, core, mats, rooms, shell, yard  # noqa: E402
from house.core import CEIL0, F0, F1, LAYERS, EXPORT_LAYERS  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "Art", "house")
DOCS = os.path.join(ROOT, "Docs", "house")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


EXTERIOR_ROOMS = {"Porch", "Garage", "Yard"}

#            name                camera                    target                   lens  mode
VIEWS = [
    ("exterior_front", (-58, -96, 30), (6, -6, 12), 38, "day"),
    ("exterior_back", (62, 92, 34), (2, 8, 10), 38, "day"),
    ("exterior_dusk", (-40, -78, 18), (6, -10, 12), 40, "dusk"),
    ("cutaway_ground", (2, -52, 118), (3, 0, 0), 40, "cut0"),
    ("cutaway_upper", (2, -52, 128), (3, 0, 11), 40, "cut1"),
    ("living", (-5.0, 0.4, F0 + 5.6), (-21.0, -10.0, F0 + 3.6), 16, "in"),
    ("dining", (-5.6, 15.4, F0 + 5.6), (-18.0, 5.5, F0 + 2.6), 17, "in"),
    ("kitchen", (7.0, 4.0, F0 + 5.8), (21.0, 11.5, F0 + 3.4), 16, "in"),
    ("office", (7.0, -3.4, F0 + 5.8), (21.0, -12.5, F0 + 3.0), 16, "in"),
    ("master", (-5.2, -0.6, F1 + 5.8), (-21.0, -9.5, F1 + 2.6), 16, "in"),
    ("master_bath", (-21.6, 5.0, F1 + 5.6), (-14.0, 13.0, F1 + 2.4), 16, "in"),
    ("kids_room", (8.4, -12.6, F1 + 5.8), (19.6, -3.0, F1 + 2.4), 16, "in"),
]


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "NONE"

    shell.build_shell()
    rooms.furnish()
    yard.build_yard()
    yard.build_lot()

    root = bpy.data.objects.new("HOUSE_Basic", None)
    root.empty_display_size = 4
    house = bpy.data.collections.new("HOUSE")
    scene.collection.children.link(house)
    house.objects.link(root)
    colls, empties = {}, {}
    for name in LAYERS:
        c = bpy.data.collections.new(f"L_{name}")
        (scene.collection if name == "Lot" else house).children.link(c)
        colls[name] = c
        e = bpy.data.objects.new(f"HOUSE_{name}", None)
        e.empty_display_size = 2
        c.objects.link(e)
        if name != "Lot":
            e.parent = root
        empties[name] = e
    objs = {name: [] for name in LAYERS}
    for piece in core.PIECES:
        ob = piece.finish(colls[piece.layer], empties[piece.layer], mats.get)
        objs[piece.layer].append(ob)
    print(f"[house] built {len(core.PIECES)} objects, {len(core.LIGHTS)} lights in {time.time() - t0:.1f} s")

    dg = bpy.context.evaluated_depsgraph_get()
    stats = {}
    for name in LAYERS:
        tris = []
        for ob in objs[name]:
            me = ob.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            tris.append((len(me.loop_triangles), ob.name))
            ob.evaluated_get(dg).to_mesh_clear()
        stats[name] = tris
        total = sum(t for t, _ in tris)
        big = max(tris) if tris else (0, "-")
        print(f"[house] {name:16s} {len(tris):4d} objects {total:8d} tris   largest {big[1]} ({big[0]})")
    over = [(t, n) for L in EXPORT_LAYERS for t, n in stats[L] if t > 20000]
    if over:
        print(f"[house] WARNING: over Roblox's 20k-triangle MeshPart limit: {over}")

    os.makedirs(os.path.join(OUT, "export"), exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    walk = clearance.check({0: objs["Ground"] + objs["GroundFurniture"], 1: objs["Upper"] + objs["UpperFurniture"]},
                           DOCS)
    for floor, r in walk.items():
        label = "ground" if floor == 0 else "upper"
        print(f"[walk] {label}: {len(r['unreachable'])} unreachable spots, {len(r['door_problems'])} door problems")
        for line in r["unreachable"]:
            print(f"[walk]   cannot reach {line}")
        for line in r["door_problems"]:
            print(f"[walk]   {line}")
    if "--check" in ARGS:
        return
    if "--no-export" not in ARGS:
        export(root, objs, empties, stats)

    lights = make_lights(scene)
    setup_render(scene)
    if "--no-render" not in ARGS:
        only = arg("--views")
        only = only.split(",") if only else None
        for name, cam, target, lens, mode in VIEWS:
            if only and name not in only:
                continue
            t1 = time.time()
            set_mode(scene, mode, objs, lights)
            set_camera(scene, cam, target, lens)
            scene.render.filepath = os.path.join(DOCS, name + ".png")
            bpy.ops.render.render(write_still=True)
            print(f"[house] rendered {name} in {time.time() - t1:.0f} s")
    set_mode(scene, "day", objs, lights)
    set_camera(scene, *VIEWS[0][1:4])
    blend = os.path.join(OUT, "house.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print(f"[house] saved {os.path.relpath(blend, ROOT)}; total {time.time() - t0:.0f} s")


# ---------------------------------------------------------------------------------------------
def export(root, objs, empties, stats):
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for name in EXPORT_LAYERS:
        empties[name].select_set(True)
        for ob in objs[name]:
            ob.select_set(True)
    path = os.path.join(OUT, "export", "HOUSE_Basic.fbx")
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", bake_space_transform=True,
        axis_forward="-Z", axis_up="Y", use_mesh_modifiers=True, mesh_smooth_type="FACE",
        path_mode="STRIP", embed_textures=False, add_leaf_bones=False,
    )
    tri = {n: t for L in stats.values() for t, n in L}
    manifest = {
        "units": "studs (1 Blender unit = 1 stud); house faces -Y; pivot = main block centre at grade",
        "objects": [{"name": ob.name, "layer": name, "kind": ob.get("kind"), "room": ob.get("room"),
                     "position": [round(c, 3) for c in ob.location], "rotation_z_deg": round(math.degrees(ob.rotation_euler.z), 2),
                     "tris": tri.get(ob.name, 0), "materials": [m.name[3:] for m in ob.data.materials]}
                    for name in EXPORT_LAYERS for ob in objs[name]],
        "doors": shell.DOORS,
        "lights": [{"name": li["name"], "owner": li["owner"], "room": li["room"], "type": li["type"],
                    "position": [round(c, 3) for c in li["pos"]], "color": [round(c * 255) for c in li["color"]],
                    "blender_watts": li["energy"],
                    "roblox": {"class": {"POINT": "PointLight", "SPOT": "SpotLight", "AREA": "SurfaceLight"}[li["type"]],
                               "brightness": round(min(4.0, 0.6 + li["energy"] / 120), 2),
                               "range": round(min(40, 8 + math.sqrt(li["energy"]) * 1.6), 1)}}
                   for li in core.LIGHTS],
        "materials": mats.ROBLOX,
    }
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"[house] exported {os.path.relpath(path, ROOT)} + manifest.json "
          f"({len(manifest['objects'])} objects, {len(shell.DOORS)} doors, {len(core.LIGHTS)} lights)")


def make_lights(scene):
    coll = bpy.data.collections.new("LIGHTS")
    scene.collection.children.link(coll)
    out = []
    for li in core.LIGHTS:
        data = bpy.data.lights.new(li["name"], li["type"])
        data.energy = li["energy"]
        data.color = li["color"]
        if li["type"] in ("POINT", "SPOT"):
            data.shadow_soft_size = li.get("radius", 0.2)
        if li["type"] == "SPOT":
            data.spot_size = li.get("spot", math.radians(90))
            data.spot_blend = li.get("blend", 0.5)
        if li["type"] == "AREA":
            data.shape = "RECTANGLE"
            data.size, data.size_y = li["size"]
        ob = bpy.data.objects.new("L_" + li["owner"], data)
        ob.location = li["pos"]
        if li["type"] == "SPOT" and "aim" not in li:
            ob.rotation_euler = (0, 0, 0)  # lights point down -Z by default
        coll.objects.link(ob)
        z = li["pos"][2]
        group = "ext" if li["room"] in EXTERIOR_ROOMS else ("up" if z > core.BASE + core.FLOOR + 0.5 else "down")
        out.append((ob, group, li["energy"]))
    return out


def setup_render(scene):
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING" if "MULTIPLE_SCATTERING" in [e.identifier for e in sky.bl_rna.properties["sky_type"].enum_items] else "HOSEK_WILKIE"
    try:
        sky.sun_disc = False
    except AttributeError:
        pass
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.angle = math.radians(1.5)
    sun_ob = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(sun_ob)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.clip_start = 0.3
    cam.data.sensor_width = 36
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.samples = int(arg("--samples", 64))
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.use_denoising = True
    c.max_bounces = 8
    c.diffuse_bounces = 4
    c.glossy_bounces = 3
    c.transmission_bounces = 6
    c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 6.0
    c.caustics_reflective = False
    c.caustics_refractive = False
    w, h = (int(v) for v in arg("--res", "1600x1000").split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene["sky"] = sky.name


def set_mode(scene, mode, objs, lights):
    sky = scene.world.node_tree.nodes[scene["sky"]]
    bg = scene.world.node_tree.nodes["Background"]
    sun = bpy.data.objects["Sun"]
    hidden = {"cut0": ("Upper", "UpperFurniture", "Roof"), "cut1": ("Roof",)}.get(mode, ())
    for name in LAYERS:
        for ob in objs[name]:
            ob.hide_render = name in hidden
    dusk = mode == "dusk"
    sun_el, sun_az = (math.radians(4), math.radians(-60)) if dusk else (math.radians(38), math.radians(-35))
    sky.sun_elevation = sun_el
    sky.sun_rotation = sun_az + math.pi
    bg.inputs["Strength"].default_value = 0.05 if dusk else 0.35
    sun.data.energy = 0.6 if dusk else 4.5
    sun.data.color = (1.0, 0.55, 0.3) if dusk else (1.0, 0.95, 0.88)
    sun.rotation_euler = (math.pi / 2 - sun_el, 0, sun_az)
    for ob, group, energy in lights:
        on = {"day": group == "ext" and False, "dusk": True, "cut0": group == "down", "cut1": group == "up",
              "in": group in ("down", "up")}[mode]
        ob.hide_render = not on
    scene.view_settings.exposure = {"day": 0.0, "dusk": 0.6, "cut0": 0.0, "cut1": 0.0, "in": 0.9}[mode]


def set_camera(scene, loc, target, lens=40):
    cam = scene.camera
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


_ = CEIL0
main()
