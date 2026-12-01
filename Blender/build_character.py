"""
Human character: athletic white male, 6'1" (1.854 m), 160 lb (72.6 kg). Safe to rerun.

  blender -b --factory-startup --python Blender/build_character.py -- [options]
  (or: python Blender/build_character.py -- ... with the `bpy` module installed)

Options:  --no-export  --no-render  --views a,b  --samples N  --res WxH  --no-hair-particles
          --text "LINE ONE\nLINE TWO"   what the t-shirt print says

Built on the CC0 MakeHuman base mesh (Blender/character/mh/): the male / young / caucasian
targets are blended with muscle 0.8 (athletic) and the height and weight sliders are solved so the
body measures 1.854 m tall and its volume x 1000 kg/m^3 = 72.6 kg. The skeleton comes from the
mesh's joint markers, with Roblox R15 bone names; the t-shirt, jeans, belt and sneakers are shells
of the body surface (so they follow it and copy its skin weights); short hair (a scalp cap plus,
for renders only, real hair strands), brows, lashes and high-poly eyes.

Outputs:
  Art/character/male_athletic.blend          rigged character (A-pose rest) + studio
  Art/character/export/HUMAN_Male.fbx         skinned meshes + R15 armature, metres
                                                 (Roblox importer: unit = Meter -> 6.6 studs tall)
  Art/character/export/HUMAN_Male.glb         same, glTF
  Art/character/manifest.json                 measurements, sliders, bones, meshes/tris
  Docs/character/*.png                    studio renders
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

from character import build as B  # noqa: E402
from character import mats as CM  # noqa: E402
from character import rig as R  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "Art", "character")
DOCS = os.path.join(ROOT, "Docs", "character")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STUD = 0.28  # metres per stud (Roblox)


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


VIEWS = [  # name, camera, target, lens
    ("front", (0.0, -5.2, 1.05), (0.0, 0.0, 0.98), 50),
    ("three_quarter", (2.9, -4.4, 1.15), (0.0, 0.0, 0.98), 50),
    ("side", (5.2, 0.0, 1.05), (0.0, 0.0, 0.98), 50),
    ("back", (-1.5, 4.4, 1.1), (0.0, 0.0, 0.98), 50),
    ("portrait", (0.48, -1.25, 1.73), (0.0, 0.0, 1.70), 85),
]


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    coll = bpy.data.collections.new("CHARACTER")
    scene.collection.children.link(coll)
    mats = CM.all_materials()
    c = B.build(coll, mats, text=arg("--text", "GROW A\nDISASTER").replace("\\n", "\n"))
    top = max(v.co.z for v in c.objects["Body"].data.vertices)
    print(f"[char] built in {time.time() - t0:.1f} s; head top {top:.3f} m (incl. {0.028:.3f} sole)")

    arm = R.make_armature(coll, c.J, top)
    missing = R.bind_body(arm, c.objects["Body"])
    print(f"[char] body bound to {len(R.BONES)} bones; {missing} vertices without weights")
    body = c.objects["Body"]
    for name, ob in c.objects.items():
        if name == "Body":
            continue
        if name in c.sources:
            R.copy_weights(arm, body, ob, c.sources[name])
        elif name.startswith(("Sneaker", "Laces")):
            R.rigid(arm, ob, "LeftFoot" if name.endswith("_L") else "RightFoot")
        elif name == "Hair":
            R.copy_weights(arm, body, ob, ob["src"])
        elif name == "Mouth":
            R.rigid(arm, ob, "Head")
        elif name in ("Watch", "WatchCase", "WatchDial"):
            R.rigid(arm, ob, "LeftLowerArm")
        elif name == "Bracelet":
            R.rigid(arm, ob, "RightLowerArm")
        elif name in ("Chain", "ShirtPrint", "Buttons"):
            R.rigid(arm, ob, "UpperTorso")
        elif name == "RipThreads":
            R.rigid(arm, ob, "RightLowerLeg")
        else:
            R.rigid(arm, ob, "Head")
    for ob in c.objects.values():
        if ob.data.polygons and any(p.use_smooth for p in ob.data.polygons):
            s = ob.modifiers.new("Subdivision", "SUBSURF")
            s.levels = 0
            s.render_levels = 1 if ob.name not in ("Body",) else 2
    _hair_particles(c, mats, "--no-hair-particles" in ARGS)

    stats = _stats(c)
    os.makedirs(os.path.join(OUT, "export"), exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    if "--no-export" not in ARGS:
        _export(arm, c, stats)

    _studio(scene)
    R.relaxed_pose(arm)
    if "--no-render" not in ARGS:
        only = arg("--views")
        only = only.split(",") if only else None
        for name, cam, target, lens in VIEWS:
            if only and name not in only:
                continue
            t1 = time.time()
            _camera(scene, cam, target, lens)
            scene.render.filepath = os.path.join(DOCS, name + ".png")
            bpy.ops.render.render(write_still=True)
            print(f"[char] rendered {name} in {time.time() - t1:.0f} s")
    _camera(scene, *VIEWS[1][1:])
    scene.camera.data.dof.use_dof = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "male_athletic.blend"))
    print(f"[char] saved; total {time.time() - t0:.0f} s")


def _hair_particles(c, mats, skip):
    """Render-only strands. Sides/back: short hair grown from the scalp itself, its length and
    density following the low taper fade. Top: a longer textured section, pushed up and back
    with a slight side sweep, clumped with flyaways."""
    if skip:
        return
    body = c.objects["Body"]
    side_dens, side_len = c.hair_side
    g_d = body.vertex_groups.new(name="hair_side_density")
    g_l = body.vertex_groups.new(name="hair_side_length")
    for i, (d, ln) in enumerate(zip(side_dens, side_len)):
        if d > 0.01:
            g_d.add([i], float(d), "REPLACE")
            g_l.add([i], float(ln), "REPLACE")
    body.data.materials.append(mats["HairStrands"])
    sm = body.modifiers.new("SideHair", "PARTICLE_SYSTEM")
    sp = sm.particle_system
    ss = sp.settings
    ss.type = "HAIR"
    ss.count = 90000
    ss.use_advanced_hair = True
    ss.normal_factor = 0.0017
    ss.object_align_factor = (0.0, 0.0006, 0.0004)  # short, standing slightly
    ss.factor_random = 0.0005
    ss.root_radius = 0.00004
    ss.tip_radius = 0.00001
    ss.radius_scale = 1.0
    ss.material = len(body.data.materials)
    ss.render_step = 3
    sp.vertex_group_density = "hair_side_density"
    sp.vertex_group_length = "hair_side_length"

    # the flat-top: strands stand straight up and every tip is cut level to one plane above the crown
    hair = c.objects["Hair"]
    fade = [d.color[0] for d in hair.data.color_attributes["fade"].data]
    top_z = max(v.co.z for v in hair.data.vertices)
    flat = top_z + 0.019
    reach = 0.03  # the longest strand (front of the box)
    vg = hair.vertex_groups.new(name="length")
    dens = hair.vertex_groups.new(name="density")
    for v in hair.data.vertices:
        f = fade[v.index]
        ln = max(0.0, min(1.0, (flat - v.co.z) / reach))
        vg.add([v.index], ln * (0.35 + 0.65 * min(1.0, f * 1.6)), "REPLACE")
        dens.add([v.index], min(1.0, f * 1.4), "REPLACE")
    hair.data.materials.append(mats["HairStrands"])
    mod = hair.modifiers.new("Strands", "PARTICLE_SYSTEM")
    ps = mod.particle_system
    st = ps.settings
    st.type = "HAIR"
    st.count = 50000
    st.use_advanced_hair = True
    st.normal_factor = 0.0016
    st.object_align_factor = (0.0, 0.0004, 0.0094)  # straight up
    st.factor_random = 0.0006
    st.child_type = "INTERPOLATED"
    st.rendered_child_count = 6
    st.child_percent = 3
    st.clump_factor = 0.35
    st.clump_shape = -0.4
    st.child_length = 0.88
    st.child_length_threshold = 0.4
    st.roughness_1 = 0.0012
    st.roughness_1_size = 1.0
    st.roughness_endpoint = 0.0016
    st.roughness_2 = 0.0016
    st.roughness_2_threshold = 0.8
    st.root_radius = 0.00005
    st.tip_radius = 0.00002
    st.radius_scale = 1.0
    st.material = len(hair.data.materials)
    ps.vertex_group_length = "length"
    ps.vertex_group_density = "density"
    st.display_step = 3
    st.render_step = 4

    brows = c.objects["Eyebrows"]
    brows.data.materials.append(mats["BrowStrands"])
    bmod = brows.modifiers.new("BrowHair", "PARTICLE_SYSTEM")
    bs = bmod.particle_system.settings
    bs.type = "HAIR"
    bs.count = 2200
    bs.use_advanced_hair = True
    bs.normal_factor = 0.0006
    bs.object_align_factor = (0.0, 0.0, 0.0011)
    bs.factor_random = 0.0003
    bs.root_radius = 0.00005
    bs.tip_radius = 0.00001
    bs.radius_scale = 1.0
    bs.material = len(brows.data.materials)


def _stats(c):
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for name, ob in c.objects.items():
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        out[name] = len(me.loop_triangles)
        ob.evaluated_get(dg).to_mesh_clear()
    print("[char] triangles (export level): " + ", ".join(f"{k} {v}" for k, v in out.items())
          + f"  total {sum(out.values())}")
    return out


def _split_body(c):
    """Copies of the body cut into head / upper / lower parts (each under Roblox's 20k triangles);
    seam vertices are duplicated with identical weights, so it still deforms as one skin."""
    import bmesh
    body = c.objects["Body"]
    lab = c.lab
    waist = c.J["pelvis"][2] + 0.075
    zs = c.body_v[:, 2]

    def part(i):
        if lab[i] in ("head", "neck"):
            return "Head"
        if lab[i] == "torso" and zs[i] > waist or lab[i].endswith(("uarm", "farm", "hand")):
            return "Upper"
        return "Lower"
    parts = []
    for name in ("Head", "Upper", "Lower"):
        ob = body.copy()
        ob.data = body.data.copy()
        ob.name = f"Body_{name}"
        body.users_collection[0].objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        drop = [f for f in bm.faces if sum(part(v.index) == name for v in f.verts) * 2 < len(f.verts)]
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        parts.append(ob)
    return parts


def _export(arm, c, stats):
    R.rest_pose(arm)
    parts = _split_body(c)
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        stats[ob.name] = len(me.loop_triangles)
        ob.evaluated_get(dg).to_mesh_clear()
    print("[char] body split for export: " + ", ".join(f"{o.name} {stats[o.name]}" for o in parts))
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for ob in list(c.objects.values()) + parts:
        ob.select_set(ob.name != "Body")
    fbx = os.path.join(OUT, "export", "HUMAN_Male.fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z",
                             axis_up="Y", use_mesh_modifiers=True, mesh_smooth_type="FACE", add_leaf_bones=False,
                             primary_bone_axis="Y", secondary_bone_axis="X", bake_anim=False)
    glb = os.path.join(OUT, "export", "HUMAN_Male.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_skins=True,
                              export_animations=False, export_apply=False, export_yup=True)
    info = c.info
    J = c.J
    sh = abs(J["l-shoulder"][0] - J["r-shoulder"][0])
    manifest = {
        "description": "Athletic white male, 6'1\" / 160 lb, MakeHuman CC0 base",
        "height_m": round(info["height_m"] + 0.028, 3), "height_barefoot_m": round(info["height_m"], 3),
        "height_studs": round((info["height_m"] + 0.028) / STUD, 2), "mass_kg_from_volume": round(info["mass_kg"], 1),
        "bmi": round(info["mass_kg"] / info["height_m"] ** 2, 1), "shoulder_joint_span_m": round(float(sh), 3),
        "makehuman_sliders": {k: round(v, 3) for k, v in info.items() if k in ("muscle", "weight", "height",
                                                                               "proportions")},
        "bones": [b[0] for b in R.BONES], "meshes": {k: v for k, v in stats.items() if k != "Body"},
        "units": "FBX and GLB in metres; Roblox import with unit 'Meter' (1 stud = 0.28 m)",
        "not_exported": ["hair strands and eyebrow strands are Blender particles (render only)"],
    }
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"[char] exported {os.path.relpath(fbx, ROOT)}, {os.path.basename(glb)}, manifest.json")
    for ob in parts:
        bpy.data.objects.remove(ob)


def _studio(scene):
    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.07, 0.075, 0.085, 1)
    bg.inputs["Strength"].default_value = 0.15
    # cyclorama: floor curving up into a back wall
    import bmesh
    bm = bmesh.new()
    prof = [(-6.0, 0.0)] + [(1.5 + 1.5 * math.sin(a), 1.5 - 1.5 * math.cos(a)) for a in
                            [math.radians(d) for d in range(0, 91, 10)]] + [(3.0, 6.0)]
    rows = [[bm.verts.new((x, y + 3.5, z)) for (y, z) in prof] for x in (-9, 9)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    me = bpy.data.meshes.new("Cyc")
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new("Cyc")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.43, 0.45, 1)
    bsdf.inputs["Roughness"].default_value = 0.7
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    cyc = bpy.data.objects.new("Cyclorama", me)
    scene.collection.objects.link(cyc)

    def area(name, loc, target, energy, size, color):
        li = bpy.data.lights.new(name, "AREA")
        li.energy, li.size, li.color = energy, size, color
        li.shape = "RECTANGLE"
        li.size_y = size * 1.6
        ob = bpy.data.objects.new(name, li)
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(ob)
    area("Key", (-2.2, -1.7, 2.6), (0, 0, 1.55), 560, 1.3, (1.0, 0.93, 0.84))
    area("Fill", (2.8, -2.6, 1.4), (0, 0, 1.3), 28, 2.6, (0.8, 0.88, 1.0))
    area("RimL", (-1.6, 2.4, 2.3), (0, 0, 1.6), 380, 0.6, (0.92, 0.96, 1.0))
    area("RimR", (2.0, 2.2, 2.1), (0, 0, 1.6), 340, 0.6, (0.92, 0.96, 1.0))
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.clip_start = 0.05
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = int(arg("--samples", 96))
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    cy.max_bounces = 8
    cy.transparent_max_bounces = 16
    cy.sample_clamp_indirect = 5.0
    w, h = (int(v) for v in arg("--res", "1000x1300").split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.4
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def _camera(scene, loc, target, lens):
    cam = scene.camera
    cam.data.lens = lens
    cam.data.dof.use_dof = lens >= 80  # soft background for the portrait, focused on the eyes
    eyes = Vector((0.0, -0.1, target[2] + 0.02))
    cam.data.dof.focus_distance = (eyes - Vector(loc)).length
    cam.data.dof.aperture_fstop = 5.6
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


main()
