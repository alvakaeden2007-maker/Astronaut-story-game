"""
Unreal Editor script: import a level kit exported from Blender (Imports/<LEVEL>/) and build it into
the open level. Use the wrappers: Tools/import_house.py or Tools/import_training_center.py
  (Tools > Execute Python Script..., or from a terminal: python Tools/ue_run.py Tools/import_house.py)
Needs the "Python Editor Script Plugin" (Tools/setup_project.ps1 enables it). Safe to run again: it
first removes everything it placed before (the <LEVEL> outliner folder) and re-imports the meshes.

What it does
  1. Imports Imports/<LEVEL>/<Prefix>_<Layer>.fbx into /Game/<LEVEL>/<Layer>/ (one static mesh per
     object, vertices in absolute level space).
  2. Works out the axis + unit conversion by matching each imported mesh's bounds with its
     bounding-box centre in layout.json (no assumptions about FBX axis settings).
  3. Places every mesh (StaticMeshActor at the origin) with "complex as simple" collision, and
     puts each hinged door in a StoryDoor actor that pivots on its hinge (falls back to a plain
     mesh if the StoryGame C++ module is not compiled yet).
  4. Adds the lights listed in layout.json and a PlayerStart.
"""

import glob
import json
import math
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else ""
LEVEL = globals().get("LEVEL", "House")  # set by the wrapper scripts
IMPORT_DIR = os.path.normpath(os.path.join(HERE, "..", "Imports", LEVEL))
DEST = "/Game/" + LEVEL
FOLDER = LEVEL

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
log = unreal.log


def import_fbx(path, dest):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", True)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = ui.get_editor_property("static_mesh_import_data")
    sm.set_editor_property("combine_meshes", False)
    sm.set_editor_property("transform_vertex_to_absolute", True)
    sm.set_editor_property("bake_pivot_in_vertex", False)
    sm.set_editor_property("auto_generate_collision", False)
    sm.set_editor_property("generate_lightmap_u_vs", True)
    sm.set_editor_property("convert_scene", True)
    tex = ui.get_editor_property("texture_import_data")
    tex.set_editor_property("material_search_location", unreal.MaterialSearchLocation.ALL_ASSETS)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", ui)
    asset_tools.import_asset_tasks([task])
    meshes = {}
    for p in task.get_editor_property("imported_object_paths"):
        a = unreal.EditorAssetLibrary.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            meshes[a.get_name()] = a
    return meshes


def find_mesh(meshes, name):
    if name in meshes:
        return meshes[name]
    for k, m in meshes.items():  # some versions prefix the file name
        if k.endswith("_" + name):
            return m
    return None


# -------------------------------------------------------------------------------------- mapping
def solve_mapping(pairs):
    """pairs: [(blender_xyz, ue_xyz)]. Returns (axis, sign, scale): ue[i] = scale*sign[i]*b[axis[i]]."""
    n = len(pairs)
    mb = [sum(b[k] for b, _ in pairs) / n for k in range(3)]
    mu = [sum(u[k] for _, u in pairs) / n for k in range(3)]
    axis, sign, scales = [], [], []
    for i in range(3):
        best = None
        for j in range(3):
            cov = sum((u[i] - mu[i]) * (b[j] - mb[j]) for b, u in pairs)
            vb = sum((b[j] - mb[j]) ** 2 for b, _ in pairs) or 1e-9
            vu = sum((u[i] - mu[i]) ** 2 for _, u in pairs) or 1e-9
            corr = cov / math.sqrt(vb * vu)
            if best is None or abs(corr) > abs(best[1]):
                best = (j, corr, cov / vb)
        axis.append(best[0])
        sign.append(1.0 if best[1] > 0 else -1.0)
        scales.append(abs(best[2]))
    scales.sort()
    return axis, sign, scales[1]


def mapper(axis, sign, scale):
    def f(p):
        return unreal.Vector(*(scale * sign[i] * p[axis[i]] for i in range(3)))
    return f


# -------------------------------------------------------------------------------------- placing
def clear_previous():
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()).startswith(FOLDER):
            actors.destroy_actor(a)


def set_complex_collision(mesh):
    try:
        body = mesh.get_editor_property("body_setup")
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"collision for {mesh.get_name()}: {e}")


def add_box_collision(mesh):
    try:
        sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        sub.remove_collisions(mesh)
        sub.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.BOX)
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"box collision for {mesh.get_name()}: {e}")


def place_mesh(mesh, label, folder):
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def yaw_between(v1, v2):
    return math.degrees(math.atan2(v1.x * v2.y - v1.y * v2.x, v1.x * v2.x + v1.y * v2.y))


def place_door(mesh, d, M, door_cls):
    hinge = M(d["hinge"])
    if door_cls is None or d["pocket"]:
        return place_mesh(mesh, d["name"], f"{FOLDER}/Doors")
    a = actors.spawn_actor_from_class(door_cls, hinge, unreal.Rotator(0, 0, 0))
    a.set_actor_label(d["name"])
    a.set_folder_path(f"{FOLDER}/Doors")
    comp = a.get_editor_property("door_mesh")
    comp.set_static_mesh(mesh)
    comp.set_relative_location(unreal.Vector(-hinge.x, -hinge.y, -hinge.z), False, False)
    v1 = M(d["closed_point"]) - hinge
    v2 = M(d["open_point"]) - hinge
    a.set_editor_property("open_yaw", round(yaw_between(v1, v2), 1))
    return a


def add_light(li, M):
    pos = M(li["position"])
    kind = li["type"]
    cls = {"POINT": unreal.PointLight, "SPOT": unreal.SpotLight, "AREA": unreal.RectLight}[kind]
    rot = unreal.Rotator(roll=0.0, pitch=-90.0 if kind != "POINT" else 0.0, yaw=0.0)
    a = actors.spawn_actor_from_class(cls, pos, rot)
    a.set_actor_label(f"Light_{li['owner']}")
    a.set_folder_path(f"{FOLDER}/Lights")
    comp_cls = {"POINT": unreal.PointLightComponent, "SPOT": unreal.SpotLightComponent,
                "AREA": unreal.RectLightComponent}[kind]
    c = a.get_component_by_class(comp_cls)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    w = li["blender_watts"]
    r, g, b = li["color"]
    c.set_light_color(unreal.LinearColor(r, g, b, 1.0))
    try:
        c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    except Exception:  # noqa: BLE001
        pass
    if kind == "AREA":
        sw, sh = li["size_m"]
        c.set_intensity(max(2.0, min(40.0, w / 250.0)))
        c.set_source_width(max(1.0, sw * 100))
        c.set_source_height(max(1.0, sh * 100))
        c.set_attenuation_radius(max(400.0, 100.0 * max(sw, sh) + 800.0))
    else:
        c.set_intensity(max(4.0, min(220.0, w * 0.55)))
        c.set_attenuation_radius(1200.0 if w > 100 else 700.0)
        c.set_source_radius(3.0)
        if kind == "SPOT":
            outer = max(20.0, min(80.0, li["spot_deg"] / 2))
            c.set_outer_cone_angle(outer)
            c.set_inner_cone_angle(outer * 0.4)


def main():
    with open(os.path.join(IMPORT_DIR, "layout.json")) as f:
        layout = json.load(f)
    # the FbxImportUI options below belong to the classic FBX importer
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX False")
    meshes = {}
    files = sorted(glob.glob(os.path.join(IMPORT_DIR, "*.fbx")))
    with unreal.ScopedSlowTask(len(files), f"Importing {LEVEL}") as task:
        task.make_dialog(True)
        for path in files:
            layer = os.path.splitext(os.path.basename(path))[0].split("_", 1)[-1]
            task.enter_progress_frame(1, f"Importing {layer}")
            meshes.update(import_fbx(path, f"{DEST}/{layer}"))
    log(f"[{LEVEL}] imported {len(meshes)} static meshes from {len(files)} files")

    pairs = []
    for o in layout["objects"]:
        m = find_mesh(meshes, o["name"])
        if m is not None and max(o["size"]) > 0.05:
            pairs.append((o["center"], m.get_bounds().origin))
    axis, sign, scale = solve_mapping(pairs)
    M = mapper(axis, sign, scale)
    log(f"[{LEVEL}] blender->UE: axes {axis} signs {sign} scale {scale:.2f}")

    door_cls = None
    for module in (unreal.SystemLibrary.get_game_name(), "StoryGame", "AstronautStory"):
        door_cls = door_cls or unreal.load_class(None, f"/Script/{module}.StoryDoor")
    if door_cls is None:
        unreal.log_warning(f"[{LEVEL}] StoryDoor class not found (C++ not compiled yet?) - doors placed as static meshes")
    doors = {d["name"]: d for d in layout.get("doors", [])}
    with unreal.ScopedEditorTransaction(f"Build {LEVEL}"):
        clear_previous()
        missing = 0
        for o in layout["objects"]:
            m = find_mesh(meshes, o["name"])
            if m is None:
                missing += 1
                continue
            if o["name"] in doors:
                add_box_collision(m)
                place_door(m, doors[o["name"]], M, door_cls)
            else:
                set_complex_collision(m)
                place_mesh(m, o["name"], f"{FOLDER}/{o['layer']}")
        for li in layout["lights"]:
            add_light(li, M)
        ps = layout["player_start"]
        p = M(ps["position"])
        t = M(ps["look_at"])
        yaw = math.degrees(math.atan2(t.y - p.y, t.x - p.x))
        start = actors.spawn_actor_from_class(unreal.PlayerStart, p + unreal.Vector(0, 0, 100),
                                              unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        start.set_folder_path(FOLDER)
    log(f"[{LEVEL}] placed {len(layout['objects']) - missing} meshes ({missing} missing), {len(doors)} doors, "
        f"{len(layout['lights'])} lights")


main()
