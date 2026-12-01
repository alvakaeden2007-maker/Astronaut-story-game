"""R15-named skeleton from the MakeHuman joint markers, skin weights, and a relaxed pose."""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

BONES = [  # name, head joint, tail joint (or callable), parent
    ("HumanoidRootNode", "pelvis", None, None),
    ("LowerTorso", "pelvis", "spine-3", "HumanoidRootNode"),
    ("UpperTorso", "spine-3", "neck", "LowerTorso"),
    ("Head", "neck", "TOP", "UpperTorso"),
    ("LeftUpperArm", "l-shoulder", "l-elbow", "UpperTorso"),
    ("LeftLowerArm", "l-elbow", "l-hand", "LeftUpperArm"),
    ("LeftHand", "l-hand", "l-finger-3-4", "LeftLowerArm"),
    ("RightUpperArm", "r-shoulder", "r-elbow", "UpperTorso"),
    ("RightLowerArm", "r-elbow", "r-hand", "RightUpperArm"),
    ("RightHand", "r-hand", "r-finger-3-4", "RightLowerArm"),
    ("LeftUpperLeg", "l-upper-leg", "l-knee", "LowerTorso"),
    ("LeftLowerLeg", "l-knee", "l-ankle", "LeftUpperLeg"),
    ("LeftFoot", "l-ankle", "l-foot-2", "LeftLowerLeg"),
    ("RightUpperLeg", "r-upper-leg", "r-knee", "LowerTorso"),
    ("RightLowerLeg", "r-knee", "r-ankle", "RightUpperLeg"),
    ("RightFoot", "r-ankle", "r-foot-2", "RightLowerLeg"),
]
FINGERS = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
for _side, _s in (("Left", "l"), ("Right", "r")):
    for _k, _f in enumerate(FINGERS, start=1):
        for _j in (1, 2, 3):
            BONES.append((f"{_side}Hand{_f}{_j}", f"{_s}-finger-{_k}-{_j}", f"{_s}-finger-{_k}-{_j + 1}",
                          f"{_side}Hand" if _j == 1 else f"{_side}Hand{_f}{_j - 1}"))


def make_armature(coll, J, top_z):
    data = bpy.data.armatures.new("Rig")
    arm = bpy.data.objects.new("Rig", data)
    coll.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, a, b, parent in BONES:
        eb = data.edit_bones.new(name)
        eb.head = Vector(J[a])
        if b is None:
            eb.tail = eb.head + Vector((0, 0.12, 0))
        elif b == "TOP":
            eb.tail = Vector((J[a][0], J["head"][1], top_z))
        else:
            eb.tail = Vector(J[b])
        if parent:
            eb.parent = data.edit_bones[parent]
        eb.use_deform = name != "HumanoidRootNode"
    bpy.ops.object.mode_set(mode="OBJECT")
    data.display_type = "STICK"
    return arm


def bind_body(arm, body):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    limit_weights(body)
    missing = sum(1 for v in body.data.vertices if not v.groups)
    return missing


def limit_weights(ob, k=4):
    names = {g.index: g.name for g in ob.vertex_groups}
    for v in ob.data.vertices:
        ws = sorted(((g.weight, g.group) for g in v.groups if g.weight > 1e-4), reverse=True)
        keep = ws[:k]
        tot = sum(w for w, _ in keep) or 1.0
        for g in list(v.groups):
            ob.vertex_groups[names[g.group]].remove([v.index])
        for w, gi in keep:
            ob.vertex_groups[names[gi]].add([v.index], w / tot, "REPLACE")


def copy_weights(arm, body, ob, src):
    """Shell vertices copy the weights of the body vertex they were made from."""
    for g in body.vertex_groups:
        ob.vertex_groups.new(name=g.name)
    names = {g.index: g.name for g in body.vertex_groups}
    bverts = body.data.vertices
    for k, i in enumerate(src):
        for g in bverts[i].groups:
            ob.vertex_groups[names[g.group]].add([k], g.weight, "REPLACE")
    attach(arm, ob)


def rigid(arm, ob, bone):
    ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    attach(arm, ob)


def by_side(arm, ob, left, right):
    gl, gr = ob.vertex_groups.new(name=left), ob.vertex_groups.new(name=right)
    for v in ob.data.vertices:
        (gl if v.co.x > 0 else gr).add([v.index], 1.0, "REPLACE")
    attach(arm, ob)


def attach(arm, ob):
    ob.parent = arm
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    # armature first, then thickness etc.
    while ob.modifiers.find("Armature") > 0:
        bpy.context.view_layer.objects.active = ob
        with bpy.context.temp_override(object=ob):
            bpy.ops.object.modifier_move_up(modifier="Armature")


def _rotate_bone(arm, name, axis, deg):
    pb = arm.pose.bones[name]
    head = arm.matrix_world.inverted() @ (arm.matrix_world @ pb.head)
    rot = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head)
    pb.matrix = rot @ pb.matrix
    bpy.context.view_layer.update()


def _rotate_axis(arm, name, axis, deg):
    pb = arm.pose.bones[name]
    head = pb.head.copy()
    rot = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-head)
    pb.matrix = rot @ pb.matrix
    bpy.context.view_layer.update()


def relaxed_pose(arm):
    """Arms down by the sides, slight elbow bend, weight a touch onto one leg."""
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()
    for side, s in (("Left", 1), ("Right", -1)):
        up = arm.pose.bones[f"{side}UpperArm"]
        d = (up.tail - up.head).normalized()
        cur = math.degrees(math.atan2(abs(d.x), -d.z))
        _rotate_bone(arm, f"{side}UpperArm", "Y", s * (cur - 11))
        _rotate_bone(arm, f"{side}UpperArm", "X", 3)
        lo = arm.pose.bones[f"{side}LowerArm"]
        d = (lo.tail - lo.head).normalized()
        _rotate_bone(arm, f"{side}LowerArm", "Y", s * math.degrees(math.atan2(abs(d.x), -d.z)) * 0.85)
        lo = arm.pose.bones[f"{side}LowerArm"]
        d = (lo.tail - lo.head).normalized()
        _rotate_bone(arm, f"{side}LowerArm", "X", math.degrees(math.atan2(-d.y, -d.z)) - 14)
    # relaxed stance: straight spine, a slight knee bend on the left leg, head turned a touch
    _rotate_bone(arm, "LeftUpperLeg", "X", -3)
    _rotate_bone(arm, "LeftLowerLeg", "X", 6)
    _rotate_bone(arm, "LeftUpperLeg", "Z", -4)
    _rotate_bone(arm, "RightUpperLeg", "Z", 3)
    _rotate_bone(arm, "Head", "Z", 4)
    # relaxed hands: fingers curl progressively, thumb tucks in
    for side in ("Left", "Right"):
        hand = arm.pose.bones[f"{side}Hand"]
        across = (arm.pose.bones[f"{side}HandPinky1"].head - arm.pose.bones[f"{side}HandIndex1"].head).normalized()
        for f, curl in (("Index", (14, 22, 14)), ("Middle", (18, 26, 16)), ("Ring", (22, 30, 18)),
                        ("Pinky", (26, 32, 20)), ("Thumb", (8, 12, 10))):
            for j, deg in enumerate(curl, start=1):
                pb = arm.pose.bones[f"{side}Hand{f}{j}"]
                d = (pb.tail - pb.head).normalized()
                ax = d.cross(across).normalized()
                if side == "Right":
                    ax = -ax
                _rotate_axis(arm, pb.name, ax, deg)
        _ = hand


def rest_pose(arm):
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()


_ = np
