"""Blender background tool for unskinned meshes and a fitted Basic Human metarig."""
import argparse
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import addon_utils
import bpy
from mathutils import Matrix


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def select(active, *others):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in (active, *others):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = active


def fixture():
    """Generate a disposable mannequin around the stock template, in metres."""
    addon_utils.enable("rigify", default_set=True, persistent=False)
    bpy.ops.object.armature_basic_human_metarig_add()
    meta = bpy.context.object
    parts = []

    def ellipsoid(center, radii, axis=None):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=center)
        obj = bpy.context.object
        obj.scale = radii
        if axis is not None:
            obj.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
        parts.append(obj)

    ellipsoid((0, .015, 1.335), (.215, .136, .365))
    ellipsoid((0, .02, 1.085), (.18, .119, .151))
    ellipsoid((0, -.013, 1.714), (.067, .069, .16))
    ellipsoid((0, -.032, 1.884), (.114, .136, .147))
    for side in ("L", "R"):
        for name, radius in (("upper_arm", .068), ("forearm", .057), ("hand", .047),
                             ("thigh", .088), ("shin", .068)):
            bone = meta.data.bones[name + "." + side]
            ellipsoid((bone.head_local + bone.tail_local) / 2,
                      (radius, radius, bone.length / 2 + radius * .85),
                      bone.tail_local - bone.head_local)
        x = meta.data.bones["foot." + side].head_local.x
        ellipsoid((x, -.062, .061), (.062, .145, .061))

    select(*parts)
    bpy.ops.object.join()
    body = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    body.data.remesh_voxel_size = .018
    bpy.ops.object.voxel_remesh()
    body.name = "Body"
    # Copy two open sleeves with a 5 mm gap. Keep the torso and hands out.
    mesh = body.data
    faces = [p.vertices[:] for p in mesh.polygons if .238 < abs(p.center.x) < .565]
    ids = sorted({i for face in faces for i in face})
    index = {v: i for i, v in enumerate(ids)}
    fabric = bpy.data.meshes.new("Sleeves")
    fabric.from_pydata([mesh.vertices[i].co + mesh.vertices[i].normal * .005 for i in ids],
                       [], [[index[i] for i in face] for face in faces])
    fabric.update()
    cloth = bpy.data.objects.new("Sleeves", fabric)
    bpy.context.collection.objects.link(cloth)
    return meta, body, [cloth]


def game_skeleton(meta):
    # Keep the fitted joint locations. Exclude Rigify helpers and control bones.
    obj = bpy.data.objects.new("Armature", bpy.data.armatures.new("Game"))
    bpy.context.collection.objects.link(obj)
    select(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bones = obj.data.edit_bones
    root = bones.new("root")
    root.tail = (.1, 0, 0)
    root.use_deform = False
    for src in meta.data.bones:
        if src.name.startswith(("heel.02.", "breast.", "pelvis.")):
            continue
        bone = bones.new(src.name)
        bone.head, bone.tail = src.head_local, src.tail_local
        bone.align_roll(src.matrix_local.to_3x3().col[2])
        bone.parent = bones[src.parent.name] if src.parent else root
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj


def audit(obj, rig):
    bones = {b.name for b in rig.data.bones if b.use_deform}
    groups = {g.index for g in obj.vertex_groups if g.name in bones}
    bad = 0
    for vertex in obj.data.vertices:
        weights = [g.weight for g in vertex.groups if g.group in groups and g.weight > 0]
        if not 1 <= len(weights) <= 4 or not abs(sum(weights) - 1) < .001:
            bad += 1
    print("TA08", obj.name, "vertices", len(obj.data.vertices), "invalid", bad)
    require(len(obj.data.vertices) and not bad, f"{obj.name}: invalid skin weights")


def finish(obj, rig):
    select(obj)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='BONE_DEFORM', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='BONE_DEFORM', lock_active=False)
    audit(obj, rig)


def transfer(body, obj, rig, robust):
    select(obj)
    if robust:
        settings = bpy.context.scene.robust_weight_transfer_settings
        settings.source_object = body
        settings.group_selection = 'DEFORM_POSE_BONES'
        require(bpy.ops.object.skin_weight_transfer() == {'FINISHED'}, "RWT failed")
    else:
        for group in body.vertex_groups:
            obj.vertex_groups.new(name=group.name)
        mod = obj.modifiers.new("Transfer", 'DATA_TRANSFER')
        mod.object = body
        mod.use_vert_data = True
        mod.data_types_verts = {'VGROUP_WEIGHTS'}
        mod.vert_mapping = 'POLYINTERP_NEAREST'
        mod.layers_vgroup_select_src = 'ALL'
        mod.layers_vgroup_select_dst = 'NAME'
        require(bpy.ops.object.modifier_apply(modifier=mod.name) == {'FINISHED'}, "Transfer failed")
    obj.parent = rig
    if not any(m.type == 'ARMATURE' and m.object == rig for m in obj.modifiers):
        obj.modifiers.new("Skin", 'ARMATURE').object = rig
    finish(obj, rig)


def bind(meta, body, garments, robust):
    rig = game_skeleton(meta)
    select(rig, body)
    require(bpy.ops.object.parent_set(type='ARMATURE_AUTO') == {'FINISHED'}, "Auto bind failed")
    finish(body, rig)
    for cloth in garments:
        transfer(body, cloth, rig, robust)
    return rig


def motion_check(rig, body, sleeves):
    # This synthetic fixture has known left/right sides and is in metres.
    def displacement(obj, side):
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return max((v.co - p.co).length for v, p in zip(obj.data.vertices, evaluated.data.vertices)
                   if side * v.co.x > .23)

    for sign, side in ((1, 'L'), (-1, 'R')):
        for name in ('forearm', 'thigh'):
            joint = rig.pose.bones[name + '.' + side]
            joint.rotation_mode = 'XYZ'
            joint.rotation_euler.x = math.pi / 2
            bpy.context.view_layer.update()
            moved = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            peak = max((v.co - p.co).length for v, p in zip(body.data.vertices, moved.data.vertices)
                       if sign * v.co.x > .05)
            same = displacement(sleeves, sign)
            opposite = displacement(sleeves, -sign)
            print("TA08 pose", joint.name, "metres", round(peak, 5), round(same, 5), round(opposite, 5))
            require(peak > .1 and opposite < .001, "Missing bend or opposite sleeve moved")
            require(same > .04 if name == 'forearm' else same < .001, "Unexpected sleeve response")
            joint.rotation_euler.x = 0
            bpy.context.view_layer.update()


def export(rig, meshes, path):
    # Keep the object transforms at identity. Bake metres into centimetres.
    for obj in [rig, *meshes]:
        obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(100, 4))
    # Rebuild cached pose matrices after changing joint positions in edit space.
    select(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.unit_settings.scale_length = .01
    bpy.context.view_layer.update()
    select(rig, *meshes)
    result = bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True,
                                      object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False,
                                      bake_anim=False, use_mesh_modifiers=False,
                                      axis_forward='-Y', axis_up='Z', use_custom_props=False,
                                      use_triangles=True, mesh_smooth_type='FACE')
    require(result == {'FINISHED'} and path.stat().st_size, "FBX export failed")
    print("TA08 FBX", len(rig.data.bones), "bones", path.stat().st_size, "bytes")


def roundtrip(path, rig, meshes):
    parents = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    sizes = sorted((len(o.data.vertices), o.dimensions.z * .01) for o in meshes)
    bpy.ops.object.select_all(action='DESELECT')
    res = bpy.ops.wm.fbx_import(filepath=str(path), use_anim=False)
    require(res == {'FINISHED'}, "Could not read FBX")
    bpy.context.view_layer.update()
    imported = bpy.context.selected_objects
    arm, = [o for o in imported if o.type == 'ARMATURE']
    require(parents == {b.name: b.parent.name if b.parent else None for b in arm.data.bones},
            "Hierarchy changed")
    copies = [o for o in imported if o.type == 'MESH']
    received = sorted((len(o.data.vertices), o.dimensions.z) for o in copies)
    require(len(sizes) == len(received) and all(
        n == m and abs(z - other) < .001 for (n, z), (m, other) in zip(sizes, received)),
        f"FBX geometry mismatch: {sizes} / {received}")
    for obj in copies:
        require(obj.find_armature() == arm, "Lost skin modifier")
        audit(obj, arm)


def engine_check(exe, folder, meshes):
    import os
    import subprocess

    require(exe.name.lower() == "unrealeditor-cmd.exe" and exe.is_file(), "Supply UnrealEditor-Cmd.exe")
    project = folder / "TestRig.uproject"
    for name in ("Content", "Config"):
        (folder / name).mkdir()
    project.write_text('{"FileVersion":3,"EngineAssociation":"5.8"}', encoding="ascii")
    zs = [v.co.z for obj in meshes for v in obj.data.vertices]
    (folder / "height.txt").write_text(str(max(zs) - min(zs)), encoding="ascii")
    script = Path(__file__).resolve().with_name("check_ue.py")
    log = folder / "check.log"
    cmd = [str(exe.resolve()), str(project.resolve()), "-run=pythonscript", f"-script={script}",
           "-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,IKRig",
           "-nullrhi", "-NoShaderCompile", "-unattended", "-nop4", "-nosplash", "-NoSound",
           "-NoLiveCoding", "-NoAutoSave", "-NoAnalytics", "-NoAssetRegistryCache",
           "-DDC=InstalledNoZenLocalFallback", f"-abslog={log.resolve()}"]
    env = dict(os.environ, TEMP=str(folder.resolve()), TMP=str(folder.resolve()))
    result = subprocess.run(cmd, cwd=folder, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW, timeout=240)
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
    matches = [line for line in lines if "LogPython: TA08_UE_PASS" in line]
    if result.returncode or not matches:
        print("\n".join([line for line in lines if "Error:" in line or "Fatal" in line][-15:]))
        raise RuntimeError(f"UE check failed, exit {result.returncode}")
    print(matches[-1])


def main():
    require(bpy.app.background and '--factory-startup' in sys.argv and
            '--disable-autoexec' in sys.argv and not bpy.data.filepath, "Use a fresh background process")
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--source", type=Path, help="Unbound .blend in metres")
    parser.add_argument("--meta", default="metarig")
    parser.add_argument("--body", default="Body")
    parser.add_argument("--cloth", action="append", default=[])
    parser.add_argument("--output", type=Path, help="New FBX, otherwise deleted after verification")
    parser.add_argument("--rwt", type=Path, help="Trusted folder containing robust_weight_transfer")
    parser.add_argument("--ue", type=Path, help="Optional UnrealEditor-Cmd.exe for isolated import")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.output
    if out:
        require(out.suffix.lower() == ".fbx" and out.parent.is_dir() and not out.exists(),
                "Supply a new .fbx path in an existing directory")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.demo:
        meta, body, garments = fixture()
    else:
        names = [args.meta, args.body, *args.cloth]
        require(len(set(names)) == len(names) and "Armature" not in names, "Duplicate or reserved name")
        with bpy.data.libraries.load(str(args.source.resolve()), link=False) as (src, dst):
            require(set(names) <= set(src.objects), "Missing objects in source")
            dst.objects = names
        meta, body, *garments = dst.objects
        for obj in dst.objects:
            bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.update()
        require(meta.type == 'ARMATURE' and len(meta.data.bones) == 29 and
                all(n in meta.data.bones for n in ("spine", "spine.006", "hand.L", "toe.R")),
                "Expected Rigify Basic Human metarig")
        for obj in dst.objects:
            require(not obj.parent and not obj.constraints and not obj.animation_data and
                    obj.matrix_world == Matrix.Identity(4) and obj.visible_get() and not obj.hide_select,
                    f"{obj.name}: apply transforms and use visible, unparented rest objects")
        for obj in [body, *garments]:
            require(obj.type == 'MESH' and obj.data.users == 1 and not obj.data.shape_keys and
                    not obj.modifiers and not obj.vertex_groups, f"{obj.name}: expected clean unbound mesh")
        require(.5 < body.dimensions.z < 3, "Check height in metres")

    if args.rwt:
        require((args.rwt / "robust_weight_transfer" / "__init__.py").is_file(), "Missing RWT")
        sys.path.insert(0, str(args.rwt.resolve()))
        require(addon_utils.enable("robust_weight_transfer", default_set=True, persistent=False),
                "Cannot load RWT")

    rig = bind(meta, body, garments, bool(args.rwt))
    require(rig.name == "Armature" and len(rig.data.bones) == 24, "Unexpected export skeleton")
    if args.demo:
        motion_check(rig, body, garments[0])
    with TemporaryDirectory(prefix="skin-") as folder:
        path = Path(folder) / "Skin.fbx"
        export(rig, [body, *garments], path)
        roundtrip(path, rig, [body, *garments])
        if args.ue:
            engine_check(args.ue, path.parent, [body, *garments])
        if out:
            # Create exclusively. A parallel export must never replace an existing file.
            import shutil
            with path.open("rb") as source, out.open("xb") as dest:
                shutil.copyfileobj(source, dest)
    print("TA08 PASS")


if __name__ == "__main__":
    main()
