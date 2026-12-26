"""Build QY_01 in Blender 5.3. Run from TA-09 with -- <model.blend> <motion.blend>."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import sys

import bpy as b
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
OUT = Path("Saved/TA09").resolve()
SK = "SK_XiaoYan_Teen_QingYi"
NAMES = ["A_QY_" + s for s in "Idle Run Dodge Punch1 Punch2 Punch3 Pull Burst".split()]
FPS = 60
API = runpy.run_path(str(HERE / "rig.py"))
BONES = API["BONES"]
T = Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Scale(100, 4)


def select(obj, *other):
    b.ops.object.select_all(action="DESELECT")
    for o in (obj, *other):
        o.select_set(True)
    b.context.view_layer.objects.active = obj


def mix(a, first, second):
    a = max(0., min(1., a))
    a = a*a*(3-2*a)
    return {first: 1-a, second: a}


def skin(name, key, co):
    x, y, z = co
    side = key[-2:]
    if name.startswith(("Peplum", "Hem", "FrontEdge")):
        # Fade to both thighs at the centre seam, preserve the girdle.
        lift = min(.94,max(0.,(1.02-z)*6.8))
        side_l = max(0., min(1., .5+x/.135))
        return {"pelvis":1-lift, "thigh_l":lift*side_l, "thigh_r":lift*(1-side_l)}
    if name.startswith(("SashTail", "SashChevron")):
        # Tighten the lead-in and follow the thigh with a softer lower tip.
        t = min(1., max(0., (1.065-z)/.5))
        follow = .67 * min(1., t*2.2) ** 2 * (1-.23*t)
        return mix(follow, "pelvis", "thigh_l")
    if key.startswith(("upperarm", "lowerarm", "hand")):
        # In the sloping sleeve cross sections equal Z is not equal axial distance.
        t = .5*(abs(x)-.166) + .866*(1.382-z)
        if t < .15:
            return mix((t+.032)/.122,'clavicle'+side,'upperarm'+side)
        if t > .42:
            return mix((t-.498)/.08,'lowerarm'+side,'hand'+side)
        return mix((t-.214)/.134,'upperarm'+side,'lowerarm'+side)
    if key.startswith(("thigh","calf")):
        if z > .84:
            return mix((z-.84)/.14, 'thigh'+side, "pelvis")
        if z < .18:
            return mix((.145-z)/.094, 'calf'+side, 'foot'+side)
        return mix((.608-z)/.192, 'thigh'+side, 'calf'+side)
    if key.startswith(("ball", "foot")):
        return mix((-y-.09)/.065, 'foot'+side, 'ball'+side)
    if key in ('spine_01', 'spine_02', 'pelvis'):
        if z < 1.17:
            return mix((z-1.027)/.138, 'pelvis','spine_01')
        return mix((z-1.17)/.13,'spine_01','spine_02')
    if key == "neck":
        return mix((z-1.42)/.08, "neck", "head")
    return {key: 1.}


def assemble(path, rig):
    with b.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
    obs = [o for o in dst.objects if o.type == "MESH" and not o.hide_render]
    for o in obs:
        if o.data.shape_keys:
            for key in o.data.shape_keys.key_blocks:
                key.value=0.
        b.context.collection.objects.link(o)
    b.context.view_layer.update()
    deps = b.context.evaluated_depsgraph_get()
    verts, faces, colors, weights, smooth, parts = [], [], [], [], [], {}
    targets = {n:{} for n in ("Fist_L","Fist_R","Blink")}
    for obj in obs:
        key = obj.get("bone") or next((k for k in BONES if obj.name.startswith(k)), None)
        if key not in BONES or key == "root":
            raise ValueError((obj.name, key))
        ev = obj.evaluated_get(deps)
        geo = ev.to_mesh()
        off = len(verts)
        for v in geo.vertices:
            co = ev.matrix_world @ v.co
            if obj.name.startswith(("Peplum", "Hem", "FrontEdge")):
                flare = min(1.,max(0.,(1.04-co.z)/.15))
                co.x *= 1 + .071*flare
                co.y *= 1 + .10*flare
            if obj.name.startswith(("SashTail","SashChevron")):
                t = max(0., min(1., (1.065-co.z)/.52))
                co.x += .059*math.sin(.65*math.pi*t)
                co.y -= .012*t
            verts.append(co)
            weights.append(skin(obj.name, key, co))
        if obj.data.shape_keys:
            keys = obj.data.shape_keys.key_blocks
            assert len(geo.vertices) == len(obj.data.vertices)
            for tag, deltas in targets.items():
                if tag in keys:
                    assert abs(keys[tag].value)<1e-6
                    for i,point in enumerate(keys[tag].data):
                        delta = ev.matrix_world.to_3x3() @ (point.co-keys[0].data[i].co)
                        if delta.length > 1e-6:
                            deltas[off+i]=delta
        parts[obj.name] = [key, off, len(verts)]
        for poly in geo.polygons:
            faces.append(tuple(off+i for i in poly.vertices))
            smooth.append(poly.use_smooth)
            colors.append(tuple(geo.materials[poly.material_index].diffuse_color))
        ev.to_mesh_clear()
        b.data.objects.remove(obj,do_unlink=True)
    ground = min(v.z for v in verts)
    if abs(ground) > .015:
        raise ValueError(f"Ground offset {ground}")
    for v in verts:
        v.z -= ground
    data = b.data.meshes.new(SK)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(b.data.materials.new("M_QY_Palette"))
    vc = data.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
    for p, color, flag in zip(data.polygons, colors, smooth):
        p.use_smooth = flag
        for i in p.loop_indices:
            vc.data[i].color = color
    data.color_attributes.active_color = vc
    mesh = b.data.objects.new(SK, data)
    b.context.collection.objects.link(mesh)
    groups = {k: mesh.vertex_groups.new(name=k) for k in BONES if k != "root"}
    for i, w in enumerate(weights):
        assert abs(sum(w.values()) - 1) < .0001 and min(w.values()) >= 0
        for k, val in w.items():
            if val > 0:
                groups[k].add([i], val, 'REPLACE')
    if any(targets.values()):
        mesh.shape_key_add(name="Basis",from_mix=False)
        for tag, deltas in targets.items():
            assert len(deltas)>0, tag
            k=mesh.shape_key_add(name=tag,from_mix=False)
            k.value=0.
            for i,delta in deltas.items():
                k.data[i].co=verts[i]+delta
        for k in mesh.data.shape_keys.key_blocks:
            k.value=0.
        assert not any(k.value for k in mesh.data.shape_keys.key_blocks)
    mesh.parent = rig
    mesh.modifiers.new("Skin", 'ARMATURE').object = rig
    data.calc_loop_triangles()
    info = dict(vertices=len(verts), triangles=len(data.loop_triangles), components=len(obs),
                swatches=len(set(colors)), height=max(v.z for v in verts)*100,
                max_weights=max(len(v.groups) for v in data.vertices), floor_correction_cm=-ground*100)
    info["morphs"]={k:len(v) for k,v in targets.items() if v}
    print("QY geometry",info)
    (OUT / "parts.json").write_text(json.dumps(parts,ensure_ascii=False),encoding="utf-8")
    return mesh,info


def save_fbx(name, anim=False):
    status = b.ops.export_scene.fbx(
        filepath=str(OUT/(name+".fbx")), use_selection=True, object_types={'MESH','ARMATURE'},
        axis_forward='-Y',axis_up='Z', add_leaf_bones=False, bake_anim=anim,
        bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=1,
        bake_anim_simplify_factor=0, bake_anim_force_startend_keying=True,
        use_custom_props=False, use_mesh_modifiers=False, use_triangles=True,
        colors_type="SRGB", prioritize_active_color=True, mesh_smooth_type="FACE")
    assert status == {"FINISHED"}


def animate(path, rig, scene):
    with b.data.libraries.load(str(path), link=False) as (src,dst):
        assert set(NAMES) <= set(src.actions), src.actions
        dst.actions = NAMES[:]
    rig.animation_data_create()
    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
    clips = {}
    for name,src in zip(NAMES,dst.actions):
        assert len(src.slots)==1
        duration = src["duration_s"]
        steps = round(duration*FPS)
        rig.animation_data.action = src
        rig.animation_data.action_slot = src.slots[0]
        scene.frame_start, scene.frame_end = 1, steps+1
        poses = []
        for i in range(steps+1):
            f = 1 + i*duration*FPS/steps
            scene.frame_set(int(f),subframe=f%1)
            poses.append({p.name:(p.rotation_quaternion.copy(),p.location.copy()) for p in rig.pose.bones})
        dst_action = b.data.actions.new("Bake_"+name)
        rig.animation_data.action = dst_action
        for i, pose in enumerate(poses,1):
            for key,(quat,pos) in pose.items():
                p = rig.pose.bones[key]
                p.rotation_quaternion, p.location = quat, pos*100
                p.keyframe_insert("rotation_quaternion",frame=i)
                p.keyframe_insert("location",frame=i)
        scene.frame_set(1)
        ref = []
        for i in range(steps+1):
            scene.frame_set(i+1)
            row = {}
            for p in rig.pose.bones:
                v = p.matrix.translation
                row[p.name] = [round(v.x,5),round(-v.y,5),round(v.z,5)]
            assert max(map(abs,row["root"])) < .001
            ref.append(row)
        select(rig)
        save_fbx(name,True)
        clips[name] = dict(steps=steps, seconds=duration, contact=src["contact_s"], poses=ref)
        print("QY baked",name,steps,ref[steps//2]["hand_l"])
    return clips


def main():
    model,motion = [Path(a).resolve() for a in sys.argv[sys.argv.index('--')+1:]]
    OUT.mkdir(exist_ok=True,parents=True)
    b.ops.wm.read_factory_settings(use_empty=True)
    scene=b.context.scene
    scene.render.fps=FPS
    rig=API['build_rig']()
    mesh, info = assemble(model,rig)
    rig.data.transform(T)
    mesh.data.transform(T,shape_keys=True)
    select(rig)
    b.ops.object.mode_set(mode="EDIT")
    b.ops.object.mode_set(mode="OBJECT")
    scene.unit_settings.scale_length=.01
    b.context.view_layer.update()
    select(rig,mesh)
    save_fbx(SK)
    select(rig)
    b.ops.wm.save_as_mainfile(filepath=str(OUT/"bind.blend"))
    info["clips"] = animate(motion,rig,scene)
    info["inputs"] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (model,motion,HERE/"rig.py")}
    info["probe"] = model.name == 'probe.blend'
    (OUT/"reference.json").write_text(json.dumps(info),encoding="utf-8")


if __name__=="__main__":
    main()
