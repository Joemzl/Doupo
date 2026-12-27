"""Build the separated QY_01 FitB lab copy. No external drivers or source edits."""
from pathlib import Path
import runpy, json, math
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector

here = Path(__file__).resolve().parent
arc = runpy.run_path(str(here/"fit_hand_arc.py"))
hand = runpy.run_path(str(here/"fit_hand.py"))
surface = runpy.run_path(str(here/"fit_surface.py"))
batch,test,fit = [surface[k] for k in ("batch","test","fit")]
work = batch["WORK"]/"TrialB"
src = work/"Hem02.blend"
h2 = arc["hand"]["h2"]
out = work/"QY_01_FitB_Study.blend"
extras = ["QY_Facing_L","QY_FacingRear_L","QY_Lining_L"]
existing = ["QY_"+s for s in ("BackFlap","FrontFlap","Tail_L","Trouser_L","Trouser_R")]
pieces = extras+existing
r = fit["ramp"]


def control(key,rig,name):
    drv = key.driver_add("value").driver
    drv.type = "AVERAGE"
    var = drv.variables.new()
    var.type = "SINGLE_PROP"
    var.targets[0].id = rig
    var.targets[0].data_path = '["'+name+'"]'


def neck(rig):
    head,collar = [bpy.data.objects["QY_"+s] for s in ("Head_H35","Collar")]
    for v in head.data.vertices:
        x,y,z = v.co
        h = max(r(z,1.466,1.515),r(math.hypot(x,y+.004),.055,.072))
        t = r(z,1.387,1.444)
        surface["set_weights"](head,v,dict(head=h,neck=t*(1-h),spine_02=(1-t)*(1-h)))
    head.data.update()
    collar.shape_key_add(name="Basis")
    key = collar.shape_key_add(name="Collar_L",from_mix=False)
    for v in key.data:
        x,y,z = v.co
        if x>0:
            v.co.z -= .012*r(z,1.415,1.457)*r(y,-.012,-.048)*r(x,.022,.048)
    rig["Collar_L"] = 0.
    control(key,rig,key.name)


def build():
    assert __debug__ and work.resolve()==work
    assert batch["digest"](src)=="d41c17353a0323e33ddc226d7faf700cfef1f718b4642280cb1f7819b85edcfc"
    assert batch["digest"](h2)=="02fefe363f6b79bb52d444fa2b56146aa2fb1dd459020d2eac8cc304873408bd"
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    original = {k:hand["read"](bpy.data.objects[k]) for k in existing}
    bpy.ops.wm.open_mainfile(filepath=str(h2),load_ui=False,use_scripts=False)
    rig = bpy.data.objects["Armature"]
    test["pose"]()
    for o in fit["scene_parts"]():
        if o.name.startswith("Digit_"):
            a,b = [arc["rings"](k.data) for k in o.data.shape_keys.key_blocks]
            arc["add"](o,{t:arc["mid"](o,a,b,t) for t in (.25,.5,.75)})
    surface["yoke"]()
    neck(rig)
    for k,(base,keys,tri,uv) in original.items():
        o = bpy.data.objects[k]
        xyz,_,indices,uv0 = hand["read"](o)
        assert np.array_equal(xyz,base) and np.array_equal(indices,tri) and np.array_equal(uv,uv0),k
        o.shape_key_add(name="Basis")
        for name,p in keys.items():
            if name!="Basis":
                o.shape_key_add(name=name,from_mix=False).data.foreach_set("co",p)
    with bpy.data.libraries.load(str(src),link=False) as (_,lib):
        lib.objects = extras[:]
    for o in lib.objects:
        bpy.context.scene.collection.objects.link(o)
        assert o.matrix_world.is_identity
        o.vertex_groups.new(name="pelvis").add(list(range(len(o.data.vertices))),1.,"REPLACE")
        o.modifiers.new("QY_01","ARMATURE").object = rig
    for name in pieces:
        keys = bpy.data.objects[name].data.shape_keys.key_blocks
        assert len(keys)==15
        for key in list(keys)[1:]:
            assert key.name.startswith("Test_")
            rig[key.name] = float(key.name=="Test_Rest")
            control(key,rig,key.name)
    rig.update_tag()
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)


def pose(rig,label,weights):
    for k in rig.keys():
        if k.startswith("Test_"):
            rig[k] = float(weights.get(k[5:],0))
    assert abs(sum(rig[k] for k in rig.keys() if k.startswith("Test_"))-1)<1.e-6
    rig["Collar_L"] = 0.
    rig.update_tag()
    test["pose"](knee=float(label[4:]) if label.startswith("Knee") else 0)
    clips = {"Run600ms":("Run",.1),"DodgePull166ms":("DodgeBack",.166)}
    for i in (100,101,102,145,146):
        t = (i-(87 if i<119 else 119))/24
        clips["F"+str(i)] = (("Run" if i<119 else "RunBack"),(t+.1)%.6) if t<1.1 else ("RunBackStop",t-1.1)
    if label not in clips:
        return
    name,seconds = clips[label]
    key = "A_QY_"+name
    spec = batch["plan"]["clips"][key]
    a = bpy.data.actions[key]
    ad = rig.animation_data_create()
    ad.action = a
    ad.action_slot = a.slots[0]
    dur,n = spec["duration_s"],spec["samples"]-1
    q = seconds/dur*n
    samples = []
    for idx in (int(q),int(q)+1):
        f = 1+60*dur*idx/n
        bpy.context.scene.frame_set(int(f),subframe=f%1)
        samples.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in rig.pose.bones})
    ad.action = None
    for k,(rot,loc) in arc["hand"]["blend"](*samples,q%1).items():
        b = rig.pose.bones[k]
        b.rotation_quaternion = rot
        b.location = loc
    fit["set_face"](0,0,0,*((.12,.78) if name=="DodgeBack" else (.58,.58)))


def metrics():
    dep = bpy.context.evaluated_depsgraph_get()
    cache = {}
    def tree(n):
        if n not in cache:
            cache[n] = BVHTree.FromObject(bpy.data.objects[n],dep)
        return cache[n]
    tests = {}
    for a in existing[:3]+extras:
        targets = existing[3:]
        if a not in ("QY_BackFlap","QY_Lining_L"):
            targets += ["QY_Forearm_L","QY_Cuff_L","QY_Palm_L"]+[
                "Digit_"+s+"_L" for s in ("Thumb","Index","Middle","Ring","Pinky")]
        if a=="QY_Tail_L":
            targets += existing[:2]
        tests[a] = {b:len(tree(a).overlap(tree(b))) for b in targets}
    return tests


def verify(file):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    rig = bpy.data.objects["Armature"]
    objects = fit["scene_parts"]()
    assert len(objects)==63 and len(rig.data.bones)==22
    report = dict(meshes=len(objects),vertices=sum(len(o.data.vertices) for o in objects),
                  triangles=sum(len(o.data.loops)-2*len(o.data.polygons) for o in objects),sha256=batch["digest"](file))
    for o in objects:
        assert o.matrix_world.is_identity
        for v in o.data.vertices:
            w = [g.weight for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones]
            assert abs(sum(w)-1)<1.e-5 and len(w)<=4,o.name
    for srcpath,digest,labels in batch["sources"]:
        assert batch["digest"](srcpath)==digest
        with bpy.data.libraries.load(str(srcpath),link=False) as (_,lib):
            lib.actions = ["A_QY_"+k for k in labels.split()]
    poses = [k[5:] for k in rig.keys() if k.startswith("Test_")]
    assert len(poses)==14
    results = {}
    for label in poses:
        pose(rig,label,{label:1})
        for name in pieces:
            keys = bpy.data.objects[name].data.shape_keys.key_blocks
            assert all(k.value==float(k.name=="Test_"+label) for k in list(keys)[1:])
        m = metrics()
        results[label] = m
        print(label,[(a,b,v) for a,g in m.items() for b,v in g.items() if v],flush=True)
    report["poses"] = results
    angles = [(a,b,0) for a in (-45,-38,-30,-20,0,20,30,38,45) for b in (-20,0,10,15,20)]
    angles.extend([(a,b,12) for a in (-45,0,45) for b in (0,20)])
    failed = []
    for yaw,down,shrug in angles:
        rig["Collar_L"] = r(yaw,30,45)*r(down,0,18)
        test["pose"](yaw,down,shrug)
        dep = bpy.context.evaluated_depsgraph_get()
        a,b = [BVHTree.FromObject(bpy.data.objects[n],dep) for n in ("QY_Head_H35","QY_Collar")]
        if a.overlap(b):
            failed.append([yaw,down,shrug,len(a.overlap(b))])
    report["neck"] = dict(samples=len(angles),failed=failed)
    print("NECK",failed)
    for t in (0,.25,.50,.75,1,0):
        test["pose"](blink=t,fist=t,look=t*15)
        for o in objects:
            if o.name.startswith("Digit_"):
                keys = o.data.shape_keys.key_blocks
                assert np.allclose([k.value for k in list(keys)[1:]],
                                   [t]+[max(0,1-abs(t*4-i)) for i in (1,2,3)])
            if o.data.shape_keys:
                for k in o.data.shape_keys.key_blocks:
                    if k.name=="Blink" or k.name.startswith("Look"):
                        assert abs(k.value-rig[k.name])<1.e-5
    print("ENDPOINTS PASS")
    (work/"study.json").write_text(json.dumps(report,indent=2))
    print(report["sha256"])


if __name__=="__main__":
    build()
    verify(out)
