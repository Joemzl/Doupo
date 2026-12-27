"""TA-10, Blender 5.3 background only. Temporary skin and FBX round trip."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector, Quaternion

api = runpy.run_path(str(Path(__file__).with_name("publish.py")))
WORK = api["BASE"] / "Saved/TA10"
ROT = Matrix.Rotation(math.pi/2, 4, 'Z')
CM = ROT @ Matrix.Scale(100, 4)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load_rig():
    spec = json.loads(api["MANIFEST"].read_text("utf8"))
    path = api["FILE"]
    require(sha256(path.read_bytes()).hexdigest() == spec["sha256"], "rig hash")
    with bpy.data.libraries.load(str(path), link=False) as (_, lib):
        lib.objects = ["Armature"]
    rig, = lib.objects
    bpy.context.scene.collection.objects.link(rig)
    require(rig.name == "Armature" and api["rows"](rig) == spec["bones"], "rest mismatch")
    contract = json.loads((api["DIR"]/"interface.json").read_text("utf8"))
    axis = Matrix(contract["blender_m_to_ue_cm"])
    for key, xyz in contract["rest_heads_ue_cm"].items():
        require((axis @ rig.data.bones[key].head_local - Vector(xyz)).length < .0001, key)
    for name, key in contract["socket_plan"].items():
        require(key == "hand_" + name[-1].lower() and key in rig.data.bones, name)
    return rig


def surface(mesh):
    uv = mesh.uv_layers
    require(len(mesh.polygons) and len(uv) and uv.active_index == 0, "need active UV0")
    for face in mesh.polygons:
        require(len(face.vertices) == 3 and face.area > 1e-12, "triangulate / zero area")
        a,b,c = [uv[0].data[i].uv for i in face.loop_indices]
        require(abs((b-a).cross(c-a)) > 1e-12, "collapsed UV")
    mesh.calc_tangents(uvmap=uv[0].name)
    result = []
    for i, loop in enumerate(mesh.loops):
        n, t = loop.normal, loop.tangent
        require(abs(n.length-1)<1e-4 and abs(t.length-1)<1e-4 and
                abs(n.dot(t))<1e-4 and abs(loop.bitangent_sign)==1, "tangent frame")
        result.append((loop.vertex_index, uv[0].data[i].uv.copy(), n.copy(), t.copy(), loop.bitangent_sign))
    mesh.free_tangents()
    return result


def weights(obj, allowed):
    rows = []
    for v in obj.data.vertices:
        w = {obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight != 0}
        require(1 <= len(w) <= 4 and set(w) <= set(allowed) and
                min(w.values()) > 0 and abs(sum(w.values())-1)<1e-5, f"{obj.name}[{v.index}] {w}")
        rows.append(w)
    return rows


def bind(obj, rig, chain):
    """Rigid part or a contiguous chain. No nearest-surface transfer across layers."""
    require(isinstance(chain, list) and 1 <= len(chain) <= 4 and len(set(chain)) == len(chain),
            "expected 1..4 distinct bones")
    bones = rig.data.bones
    require(all(k in bones and bones[k].use_deform for k in chain), "invalid deform bone")
    require(all(bones[b].parent == bones[a] for a,b in zip(chain,chain[1:])), "disconnected chain")
    require(obj.type == 'MESH' and not obj.parent and not obj.constraints and not obj.modifiers
            and not obj.vertex_groups and obj.matrix_world.is_identity and obj.data.users == 1
            and not obj.animation_data and not obj.data.animation_data and obj.visible_get(),
            f"prepare clean single-user mesh: {obj.name}")
    keys = obj.data.shape_keys
    if keys:
        require(keys.use_relative and not keys.animation_data and
                all(k.value == 0 and k.relative_key == keys.reference_key for k in list(keys.key_blocks)[1:]),
                "need neutral relative shape keys")
    surface(obj.data)
    groups = [obj.vertex_groups.new(name=k) for k in chain]
    for v in obj.data.vertices:
        scores = []
        for k in chain:
            b = bones[k]
            d = b.tail_local-b.head_local
            p = v.co-b.head_local
            gap = p - d * min(1.,max(0.,p.dot(d)/d.length_squared))
            scores.append((gap.length_squared + .025**2)**-2)
        kept = [s if s >= .01*max(scores) else 0. for s in scores]
        for group,s in zip(groups,kept):
            if s:
                group.add([v.index], s/sum(kept), 'REPLACE')
    obj.modifiers.new("TA10", 'ARMATURE').object = rig
    return weights(obj, chain)


def strips():
    # Planar UV strips, deliberately not anatomical. No test mesh is retained.
    plan = {}
    for side,sign in (("l",1),("r",-1)):
        name = "Strip_" + side
        plan[name] = ["upperarm_"+side, "lowerarm_"+side]
        mesh = bpy.data.meshes.new(name)
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        verts = [((.307 + .015*i)*sign, .012 + dy, 1.138 - .026*i)
                 for i in range(-4,5) for dy in (-.016,.016)]
        faces = [(i,i+1,i+2) for i in range(0,16,2)] + [(i+1,i+3,i+2) for i in range(0,16,2)]
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for l in mesh.loops:
            uv.data[l.index].uv = (l.vertex_index//2 / 8, l.vertex_index%2)
        obj.shape_key_add(name="Basis")
        key = obj.shape_key_add(name="Probe_"+side)
        key.value = 0
        key.data[9].co.y += .004
    bpy.context.view_layer.update()
    return plan


def points(obj):
    bpy.context.view_layer.update()
    e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [e.matrix_world @ v.co for v in e.data.vertices]


def delta(a,b):
    require(len(a)==len(b), "count mismatch")
    return max((x-y).length for x,y in zip(a,b))


def reject_bad_inputs(rig,obj):
    checks = []
    def reject(label, run):
        try:
            run()
        except ValueError:
            checks.append(label)
        else:
            raise AssertionError(label)
    chain = ["upperarm_l","lowerarm_l"]
    reject("root",lambda:bind(obj,rig,["root"]))
    reject("cross-arm",lambda:bind(obj,rig,["upperarm_l","lowerarm_r"]))
    reject("unweighted",lambda:weights(obj,chain))
    key = obj.data.shape_keys.key_blocks[1]
    key.value = .5
    reject("active morph",lambda:bind(obj,rig,chain))
    key.value = 0
    uv = obj.data.uv_layers[0].data
    first = uv[0].uv.copy()
    uv[0].uv = uv[1].uv
    reject("collapsed UV",lambda:surface(obj.data))
    uv[0].uv = first
    return checks


def exercise(rig, objects):
    rest = {k:points(o) for k,o in objects.items()}
    stats = {}
    for side,other in (("l","r"),("r","l")):
        k = "Strip_"+side
        far = "Strip_"+other
        key = objects[k].data.shape_keys.key_blocks[1]
        key.value = 1
        require(abs(delta(points(objects[k]),rest[k])-.004)<1e-6, "probe shape")
        key.value = 0
        p = rig.pose.bones["lowerarm_"+side]
        p.rotation_quaternion = Quaternion((1,0,0),math.pi/2)
        moved = delta(rest[k],points(objects[k]))
        leak = delta(rest[far],points(objects[far]))
        p.matrix_basis = Matrix.Identity(4)
        reset = delta(rest[k],points(objects[k]))
        require(moved>.1 and leak<1e-6 and reset<1e-6, "bend / leak / reset")
        stats[side] = [round(v*1000,5) for v in (moved,leak,reset)]
    return stats


def export(path, rig, objects):
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.data.transform(CM)
    for obj in objects.values():
        obj.data.transform(CM,shape_keys=True)
        obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.unit_settings.scale_length = .01
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,
        object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,
        use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',use_tspace=True,
        use_triangles=True,mesh_smooth_type="FACE",use_custom_props=False)
    require(result == {'FINISHED'} and path.stat().st_size, "FBX export")


def shapes(obj):
    keys = obj.data.shape_keys
    return {k.name:[obj.matrix_world @ v.co for v in k.data]
            for k in list(keys.key_blocks)[1:]} if keys else {}


def roundtrip(path, rig, objects, plan):
    ref = api["rows"](rig)
    snapshot = {k:(points(o), weights(o,plan[k]), surface(o.data), shapes(o))
                for k,o in objects.items()}
    export(path,rig,objects)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    require(bpy.ops.wm.fbx_import(filepath=str(path),use_anim=False,
            ignore_leaf_bones=False,use_custom_normals=True) == {'FINISHED'}, "FBX import")
    bpy.context.view_layer.update()
    arm, = [o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    meshes = {o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    require(set(meshes) == set(plan), f"object names {list(meshes)}")
    require({k:v["parent"] for k,v in ref.items()} == {k:v["parent"] for k,v in api["rows"](arm).items()},
            "hierarchy")
    # File data is already turned +90 degrees. Reader handles centimetres separately.
    rot = ROT.to_3x3()
    err = max((arm.matrix_world @ arm.data.bones[k].head_local - rot @ Vector(v["head_m"])).length
              for k,v in ref.items())
    rotation_error = max(
        ((arm.matrix_world @ arm.data.bones[k].matrix_local).to_3x3().normalized().col[j]
         - (rot @ Matrix(v["rest"]).to_3x3()).col[j]).length
        for k,v in ref.items() for j in range(3))
    require(rotation_error<1e-4, f"bone axes {rotation_error}")
    require(err<1e-5, "FBX axes / units")
    pos = wt = morph = frame = 0.
    for k,o in meshes.items():
        require(o.find_armature()==arm, "lost armature")
        vs,ws,loops,keys = snapshot[k]
        pos = max(pos,delta(points(o),[rot @ v for v in vs]))
        for before,after in zip(ws,weights(o,plan[k])):
            wt = max(wt,max(abs(before.get(b,0)-after.get(b,0)) for b in plan[k]))
        new = shapes(o)
        require(keys.keys()==new.keys(), f"shape names {list(new)}")
        for name in keys:
            morph = max(morph,delta(new[name],[rot @ v for v in keys[name]]))
        ls = surface(o.data)
        require(len(ls)==len(loops), "corner count")
        normal_rot = o.matrix_world.to_quaternion()
        for (i,u,n,t,s),(j,v,m,r,h) in zip(loops,ls):
            require(i==j and (u-v).length<1e-5 and s==h, "UV, order or bitangent sign")
            frame = max(frame,(rot@n-normal_rot@m).length,(rot@t-normal_rot@r).length)
    require(max(pos,wt,morph)<1e-5 and frame<.001, f"roundtrip {pos,wt,morph,frame}")
    return dict(bones=len(ref),parts=len(meshes),vertices=sum(len(v[0]) for v in snapshot.values()),
                shape_keys=sum(len(v[3]) for v in snapshot.values()),max_head_error_m=err,
                max_rest_axis_delta=rotation_error,
                max_position_error_m=pos,max_shape_error_m=morph,max_weight_delta=wt,
                max_normal_or_rebuilt_tangent_delta=frame)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test",action="store_true")
    mode.add_argument("--source",type=Path)
    parser.add_argument("--plan",type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    WORK.mkdir(parents=True,exist_ok=True)
    report = {"blender":bpy.app.version_string,"self_test":args.self_test}
    if args.self_test:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        plan = strips()
    else:
        require(args.source.suffix.lower()==".blend" and args.plan, "clean blend + plan required")
        info = json.loads(args.plan.read_text("utf8"))
        digest = sha256(args.source.read_bytes()).hexdigest()
        require(info["sha256"]==digest, "source hash")
        report["source_sha256"] = digest
        plan = info["parts"]
        bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()),use_scripts=False,load_ui=False)
    scene = bpy.context.scene
    require(scene.unit_settings.scale_length==1 and not bpy.data.armatures and not bpy.data.libraries,
            "require metre scene without existing rigs or links")
    objects = {o.name:o for o in scene.objects if o.type=='MESH'}
    require(objects and objects.keys()==plan.keys(), "plan must cover exactly the visible scene meshes")
    rig = load_rig()
    if args.self_test:
        report["rejected"] = reject_bad_inputs(rig,objects["Strip_l"])
    for k,o in objects.items():
        bind(o,rig,plan[k])
    if args.self_test:
        report["bend_opposite_reset_mm"] = exercise(rig,objects)
    with TemporaryDirectory(dir=WORK) as tmp:
        report["fbx"] = roundtrip(Path(tmp)/"trial.fbx",rig,objects,plan)
    print("TA10 TRIAL PASS",json.dumps(report,indent=2))
    (WORK/("probe.json" if args.self_test else "trial.json")).write_text(
        json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()
