"""Illuminated room-name signs over the doors (text meshes on dark plates)."""

import math

import bpy
from mathutils import Vector

from house import mats

from . import plan


def make_signs(coll):
    out = []
    plate_mat, text_mat = mats.get("Sign_Plate"), mats.get("Sign_Text")
    for text, loc, yaw, size in plan.SIGNS:
        cu = bpy.data.curves.new("SignText", "FONT")
        cu.body = text
        cu.size = size
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = 0.004
        t = bpy.data.objects.new("Sign", cu)
        coll.objects.link(t)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(t.evaluated_get(dg))
        bpy.data.objects.remove(t)
        bpy.data.curves.remove(cu)
        width = max((v.co.x for v in me.vertices), default=0.5) * 2 + 0.3
        me.materials.append(text_mat)
        ob = bpy.data.objects.new("Sign_" + text.title().replace(" ", "")[:30], me)
        coll.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (math.pi / 2, 0, yaw)
        out.append(ob)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        plate = bpy.context.active_object
        for c in plate.users_collection:
            c.objects.unlink(plate)
        coll.objects.link(plate)
        plate.name = ob.name + "_Plate"
        plate.scale = (width, 0.04, size * 1.9)
        plate.rotation_euler = (0, 0, yaw)
        back = Vector((math.sin(yaw), -math.cos(yaw), 0.0)) * -0.025
        plate.location = Vector(loc) + back
        plate.data.materials.append(plate_mat)
        out.append(plate)
    return out
