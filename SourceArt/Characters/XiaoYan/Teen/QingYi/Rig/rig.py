"""TA-09 v01, metres, Z up, front -Y, left +X. No side effects on import."""
VERSION = "QY_01"
# name: (parent, head, tail)
BONES = {
    "root": (None, (0, 0, 0), (.10, 0, 0)),
    "pelvis": ("root", (0, 0, .91), (0, 0, 1.075)),
    "spine_01": ("pelvis", (0, 0, 1.075), (0, 0, 1.235)),
    "spine_02": ("spine_01", (0, 0, 1.235), (0, 0, 1.425)),
    "neck": ("spine_02", (0, 0, 1.425), (0, -.008, 1.515)),
    "head": ("neck", (0, -.008, 1.515), (0, -.008, 1.70)),
}
for side, sign in (("_l", 1), ("_r", -1)):
    shoulder = (.166 * sign, 0, 1.382)
    elbow = (.307 * sign, .012, 1.138)
    wrist = (.435 * sign, -.016, .916)
    hip = (.092 * sign, 0, .924)
    knee = (.115 * sign, -.025, .512)
    ankle = (.138 * sign, .002, .088)
    toe = (.138 * sign, -.122, .034)
    BONES.update({
        "clavicle" + side: ("spine_02", (.022 * sign, 0, 1.384), shoulder),
        "upperarm" + side: ("clavicle" + side, shoulder, elbow),
        "lowerarm" + side: ("upperarm" + side, elbow, wrist),
        "hand" + side: ("lowerarm" + side, wrist, (.502 * sign, -.027, .80)),
        "thigh" + side: ("pelvis", hip, knee),
        "calf" + side: ("thigh" + side, knee, ankle),
        "foot" + side: ("calf" + side, ankle, toe),
        "ball" + side: ("foot" + side, toe, (.138 * sign, -.19, .034)),
    })


def build_rig(name="Armature"):
    """Create only the armature. Returns an active object in Object mode."""
    import bpy
    from mathutils import Vector

    if bpy.context.mode != "OBJECT" or bpy.data.objects.get(name):
        raise ValueError("Use Object mode and a free object name")
    bpy.ops.object.select_all(action="DESELECT")
    rig = bpy.data.objects.new(name, bpy.data.armatures.new("QY_01"))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    rig.show_in_front = True
    rig["protocol"] = VERSION
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones
    for key, (parent, head, tail) in BONES.items():
        bone = bones.new(key)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = bones[parent]
        bone.use_connect = False
        bone.use_deform = key != "root"
        z = (0, 0, 1) if key.startswith(("root", "clavicle")) else Vector((1, 0, 0)).cross(bone.vector)
        bone.align_roll(z)
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in rig.pose.bones:
        p.rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    return rig


if __name__ == "__main__":
    build_rig()
