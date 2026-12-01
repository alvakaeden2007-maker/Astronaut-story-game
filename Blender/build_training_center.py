"""
Astronaut training center - a large single-storey campus of training halls, labs, operations,
medical and living spaces on a connected hallway network (safe to rerun; deterministic).

  blender -b --factory-startup --python Blender/build_training_center.py -- [options]
  (or: python Blender/build_training_center.py -- ... with the `bpy` module installed)

Options:  --no-render  --views a,b  --samples N  --res WxH

Metres, X east / Y north, main entrance on the south. Plan + shell generation in
training_center/plan.py, room contents in training_center/equipment.py, the room-ideas list in
Docs/training_center/ROOMS.md.

Outputs:
  Art/training_center/training_center.blend
  Docs/training_center/*.png        aerial, roof-off cutaway, plan, interiors
"""

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

from house import core, mats  # noqa: E402
from training_center import tcmats  # noqa: E402,F401  (registers the materials)
from training_center import dome, equipment, plan  # noqa: E402
from training_center.signs import make_signs  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "Art", "training_center")
DOCS = os.path.join(ROOT, "Docs", "training_center")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


#  name            camera                    target               lens  mode
VIEWS = [
    ("aerial", (170, -260, 140), (0, -25, 0), 32, "day"),
    ("dome_approach", (34, -205, 4.0), (0, -96, 15), 26, "day"),
    ("dome_interior", (7, -117, 1.7), (-1, -94, 17), 16, "in"),
    ("cutaway", (-170, -210, 190), (0, -10, 0), 30, "cut"),
    ("plan", (0, -28, 400), (0, -28, 0), 0, "plan"),
    ("nbl", (-116, 64, 15.0), (-92, 34, -8), 18, "in"),
    ("centrifuge", (-54, 64, 9.0), (-34, 44, 3.0), 18, "in"),
    ("mockup_hall", (5, 31, 7.5), (35, 50, 4.0), 18, "in"),
    ("lunar_yard", (66, 31, 9.0), (95, 50, 1.0), 18, "in"),
    ("mission_control", (-28, -28, 4.5), (-55, -17, 3.0), 16, "in"),
    ("multi_axis", (-33, 18, 6.5), (-43.5, 11.5, 4.0), 18, "in"),
    ("cafeteria", (66, -29, 3.6), (90, -12, 1.2), 16, "in"),
    ("concourse", (-40, -2, 2.2), (60, 0, 2.5), 22, "in"),
]


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    grid = plan.rasterise()
    runs = plan.boundaries(grid)
    ops = plan.plan_openings(runs)
    plan.build_walls(runs, ops)
    plan.build_floors_roofs()
    dome.build_dome(plan.BY_ID["Lobby"])
    equipment.build()
    print(f"[tc] {len(plan.SPACES)} spaces, {len(runs)} wall runs, "
          f"{sum(len(o) for o in ops.values())} openings")

    colls = {}

    def coll(name):
        if name not in colls:
            c = bpy.data.collections.new(f"TC_{name}")
            scene.collection.children.link(c)
            colls[name] = c
        return colls[name]

    objs = {}
    for piece in core.PIECES:
        ob = piece.finish(coll(piece.layer), None, mats.get)
        objs.setdefault(piece.layer, []).append(ob)
    objs["Signs"] = make_signs(coll("Signs"))
    ground(coll("Site"))
    tris = 0
    for layer, lst in objs.items():
        n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in lst if o.type == "MESH")
        tris += n
        print(f"[tc] {layer:10s} {len(lst):4d} objects {n:9d} tris")
    print(f"[tc] total {tris} tris; built in {time.time() - t0:.0f} s")

    lights = make_lights(scene)
    setup_render(scene)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    if "--no-render" not in ARGS:
        only = arg("--views")
        only = only.split(",") if only else None
        for name, cam, target, lens, mode in VIEWS:
            if only and name not in only:
                continue
            t1 = time.time()
            set_mode(scene, mode, colls, lights)
            set_camera(scene, cam, target, lens)
            scene.render.filepath = os.path.join(DOCS, name + ".png")
            bpy.ops.render.render(write_still=True)
            print(f"[tc] rendered {name} in {time.time() - t1:.0f} s")
    set_mode(scene, "day", colls, lights)
    set_camera(scene, *VIEWS[0][1:4])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "training_center.blend"))
    print(f"[tc] saved; total {time.time() - t0:.0f} s")


def ground(coll):
    """Site: lawn, car park, entry plaza and a road (not part of the building)."""
    p = core.Piece("Site", "Site", kind="Site")
    bx0, bx1, by0, by1 = -121, 121, -69, 69  # building footprint (the lawn must not run under the pools)
    for a0, a1, b0, b1 in ((-260, bx0, -210, 170), (bx1, 260, -210, 170), (bx0, bx1, by1, 170), (bx0, bx1, -210, by0)):
        p.box("Grass", (a1 - a0, b1 - b0, 0.3), ((a0 + a1) / 2, (b0 + b1) / 2, -0.36))
    # under the building: ground everywhere except beneath the pool pits
    holes = [h for sp in plan.SPACES for h in sp.holes]
    xs = sorted({bx0, bx1} | {h[0] for h in holes} | {h[1] for h in holes})
    ys = sorted({by0, by1} | {h[2] for h in holes} | {h[3] for h in holes})
    for a0, a1 in zip(xs, xs[1:]):
        for b0, b1 in zip(ys, ys[1:]):
            mx, my = (a0 + a1) / 2, (b0 + b1) / 2
            if not any(h[0] < mx < h[1] and h[2] < my < h[3] for h in holes):
                p.box("Grass", (a1 - a0, b1 - b0, 0.3), (mx, my, -0.36))
    p.box("Pavers", (70, 46, 0.1), (0, -150, -0.05))  # entry plaza in front of the dome
    p.cyl("Pavers", 34.0, 0.1, (0, -96, -0.12), seg=96)
    p.box("Asphalt", (200, 60, 0.1), (150, -150, -0.12))
    for k in range(20):
        p.box("Paint_White", (0.15, 5.0, 0.02), (80 + k * 3, -132, -0.06))
        p.box("Paint_White", (0.15, 5.0, 0.02), (80 + k * 3, -168, -0.06))
    p.box("Asphalt", (520, 14, 0.1), (0, -190, -0.12))
    p.finish(coll, None, mats.get)


def make_lights(scene):
    out = []
    lc = bpy.data.collections.new("TC_RoomLights")
    scene.collection.children.link(lc)
    for s, loc, sx, sy, power in plan.LIGHTS:
        li = bpy.data.lights.new(f"Room_{s.id}", "AREA")
        li.shape = "RECTANGLE"
        li.size, li.size_y = sx, sy
        li.energy = power
        li.color = (1.0, 0.97, 0.92)
        ob = bpy.data.objects.new(f"Room_{s.id}", li)
        ob.location = loc
        lc.objects.link(ob)
        out.append(ob)
    return out


def setup_render(scene):
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(42)
    sky.sun_rotation = math.radians(150)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.3
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3.0
    sun.angle = math.radians(1.0)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(48), 0, math.radians(-30))
    scene.collection.objects.link(so)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.clip_start = 0.1
    cam.data.clip_end = 2000
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.samples = int(arg("--samples", 48))
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.04
    c.use_denoising = True
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 2
    c.transmission_bounces = 4
    c.sample_clamp_indirect = 5.0
    w, h = (int(v) for v in arg("--res", "1600x1000").split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def set_mode(scene, mode, colls, lights):
    roof_hidden = mode in ("cut", "plan")
    for name, c in colls.items():
        for ob in c.objects:
            ob.hide_render = roof_hidden and name == "Roof"
    for ob in lights:
        ob.hide_render = mode not in ("in",)
    bpy.data.objects["Sun"].hide_render = False
    scene.view_settings.exposure = {"day": -0.6, "cut": -0.6, "plan": -0.8, "in": -0.2}[mode]
    bpy.data.objects["Sun"].hide_render = mode == "in" and False
    cam = scene.camera.data
    cam.type = "ORTHO" if mode == "plan" else "PERSP"
    cam.ortho_scale = 320


def set_camera(scene, loc, target, lens):
    cam = scene.camera
    if lens:
        cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


main()
