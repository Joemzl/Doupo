"""TA-07. Run in background with --factory-startup. No project data or file output."""
import math
import sys

import addon_utils
import bpy

if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Use a fresh background process with --factory-startup")


def shell(radius, height, segments, rings):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=(0, 0, 1))
    obj = bpy.context.object
    obj.scale = (radius, radius, height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def check_weights(obj, label, normalized=True):
    totals = [sum(g.weight for g in v.groups) for v in obj.data.vertices]
    bad = sum(abs(total - 1) > 0.001 for total in totals)
    empty = sum(total < 1e-6 for total in totals)
    print("TA07", label, len(totals), "range", min(totals), max(totals), "bad", bad, "empty", empty)
    assert empty == 0 and (not normalized or bad == 0)


def bend(obj, arm):
    joint = arm.pose.bones["lower"]
    joint.rotation_mode = 'XYZ'
    joint.rotation_euler.x = math.pi / 2
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    delta = max((a.co - b.co).length for a, b in zip(obj.data.vertices, evaluated.data.vertices))
    print("TA07", obj.name, "max displacement", delta)
    assert delta > 0.25
    joint.rotation_euler.x = 0
    bpy.context.view_layer.update()


print("TA07 Blender", bpy.app.version_string)
addon_utils.enable("rigify", default_set=True, persistent=False)
bpy.ops.object.armature_basic_human_metarig_add()
meta = bpy.context.object
print("TA07 template", len(meta.data.bones))
result = bpy.ops.pose.rigify_generate()
assert result == {'FINISHED'}
rig = meta.data.rigify_target_rig
deform = [b for b in rig.data.bones if b.use_deform]
assert deform
print("TA07 total", len(rig.data.bones), "deform", len(deform),
      "non-deform parents", sum(bool(b.parent and not b.parent.use_deform) for b in deform))

# Separate two-bone fixture for skinning and weight transfer.
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.armature_add(enter_editmode=True)
armature = bpy.context.object
bones = armature.data.edit_bones
lower = bones.new("lower")
lower.head = (0, 0, 1)
lower.tail = (0, 0, 2)
lower.parent = bones[0]
lower.use_connect = True
bpy.ops.object.mode_set(mode='OBJECT')
body = shell(0.2, 1.05, 24, 32)
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
result = bpy.ops.object.parent_set(type='ARMATURE_AUTO')
assert result == {'FINISHED'}
check_weights(body, "raw", normalized=False)
bpy.context.view_layer.objects.active = body
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
check_weights(body, "normalized")
bend(body, armature)

outer = shell(0.225, 1.062, 32, 40)
for group in body.vertex_groups:
    outer.vertex_groups.new(name=group.name)
transfer = outer.modifiers.new("Transfer", 'DATA_TRANSFER')
transfer.object = body
transfer.use_vert_data = True
transfer.data_types_verts = {'VGROUP_WEIGHTS'}
transfer.vert_mapping = 'POLYINTERP_NEAREST'
transfer.layers_vgroup_select_src = 'ALL'
transfer.layers_vgroup_select_dst = 'NAME'
result = bpy.ops.object.modifier_apply(modifier=transfer.name)
assert result == {'FINISHED'}
check_weights(outer, "transferred")
outer.modifiers.new("Skin", 'ARMATURE').object = armature
bend(outer, armature)
print("TA07 PASS")
