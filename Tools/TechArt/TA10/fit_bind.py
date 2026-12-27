"""TA-10 FitA v01. Build only the pinned ART-29 working copy, metres, 22 bones."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import math
import bpy
from mathutils import Matrix
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
DIR = BASE/"Saved/TA10/FitA"
SOURCE = DIR/"QY_A_Tri.blend"
SHA = "77a802bb2a1b96dd3d173487109c459a068179e4421555076090f972ee603b59"
OUT = DIR/"QY_01_FitA_TA10_v01.blend"
eye = runpy.run_path(str(HERE/"head_trial.py"))
assert __debug__ and DIR.resolve()==DIR


def ramp(x,a,b):
    t = max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)


def weight(name,xyz):
    x,y,z = (v*100 for v in xyz)
    a = abs(x)
    s = "_l" if x>0 else "_r"
    def mix(a,b,t):
        return {a:1-t,b:t}
    def add(w,k,t):
        return {**{g:r*(1-t) for g,r in w.items()},k:t}
    def neck():
        w = mix("spine_02","neck",ramp(z,138.7,144.4))
        h = max(ramp(z,144.6,150),ramp(math.hypot(a,y+.4),4.0,5.6))
        return add(w,"head",h)
    def shoulder():
        upper = ramp(a,11,21.2)*ramp(z,142.5,134)
        w = mix("spine_02","clavicle"+s,ramp(a,5,14.5)*ramp(z,123,137))
        return add(w,"upperarm"+s,upper)
    if name=="QY_Head_H35":
        return neck()
    if name=="QY_Neck":
        return mix("spine_02","neck",ramp(z,138.7,144.4))
    if name=="QY_Collar":
        return mix("spine_02","clavicle"+s,.62*ramp(a,5,14))
    if name=="QY_Tunic":
        return add(shoulder(),"spine_01",ramp(z,131,114))
    if name.startswith(("QY_Ring","QY_Cord")):
        return {"spine_02":1}
    if name.startswith(("QY_Sleeve","QY_Cuff","QY_Forearm","QY_Palm")):
        e = (a-30.7)*.5-(z-113.8)*.866
        u = (a-43.5)*.5-(z-91.6)*.866
        if e<-8:
            return shoulder()
        w = mix("upperarm"+s,"lowerarm"+s,ramp(e,-5,5))
        return add(w,"hand"+s,ramp(u,-4,2.5))
    if name.startswith("QY_Boot"):
        w = mix("foot"+s,"calf"+s,ramp(z,6,16))
        return add(w,"ball"+s,.76*ramp(-y,9,14.5)*ramp(z,8,3))
    if name.startswith("QY_Trouser"):
        side = "_"+name[-1].lower()
        w = mix("thigh"+side,"calf"+side,ramp(z,59,43))
        return add(w,"pelvis",ramp(z,80,96)*ramp(a,16,0))
    if name.startswith("QY_Tail"):
        return mix("pelvis","thigh_l",ramp(z,102,79))
    if name in ("QY_FrontFlap","QY_BackFlap"):
        t = ramp(z,101,82)
        v = ramp(x,-5,5)
        return {"pelvis":1-t,"thigh_l":t*v,"thigh_r":t*(1-v)}
    if name=="QY_Belt":
        return {"pelvis":1}
    if name.startswith("Digit_"):
        return {"hand_"+name[-1].lower():1}
    return {"head":1}


def bind(obj,rig):
    transform = obj.matrix_world.copy()
    obj.parent = None
    obj.data.transform(transform,shape_keys=True)
    obj.matrix_world = Matrix.Identity(4)
    groups = {}
    for v in obj.data.vertices:
        w = weight(obj.name,v.co)
        assert abs(sum(w.values())-1)<1e-6
        for bone,k in w.items():
            if k<=0:
                continue
            assert bone in rig.data.bones
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([v.index],k,'REPLACE')
    obj.modifiers.new("QY_01","ARMATURE").object = rig
    if obj.data.shape_keys:
        for k in list(obj.data.shape_keys.key_blocks)[1:]:
            k.name = k.name.replace("Flex_","Fist_")
            driver = k.driver_add("value").driver
            driver.type = "AVERAGE"
            var = driver.variables.new()
            var.type = "SINGLE_PROP"
            var.targets[0].id = rig
            var.targets[0].data_path = '["'+k.name+'"]'
            k.value = 0


def scene_parts():
    return [o for o in bpy.context.scene.objects if o.type=="MESH"]


def check():
    rig = bpy.data.objects["Armature"]
    bones = set(rig.data.bones.keys())
    assert len(bones)==22
    count = verts = tris = 0
    stats = {}
    for obj in scene_parts():
        assert obj.matrix_world.is_identity and obj.modifiers["QY_01"].object==rig
        groups = {g.index for g in obj.vertex_groups if g.name in bones}
        assert groups
        for v in obj.data.vertices:
            w = [g.weight for g in v.groups if g.group in groups]
            assert 0<len(w)<=4 and abs(sum(w)-1)<1e-5
            count = max(count,len(w))
        assert all(len(p.vertices)==3 for p in obj.data.polygons)
        verts += len(obj.data.vertices)
        tris += len(obj.data.polygons)
        if obj.data.shape_keys:
            for k in list(obj.data.shape_keys.key_blocks)[1:]:
                stats[k.name] = stats.get(k.name,0)+1
    assert stats["Blink"]==8 and stats["Fist_L"]==stats["Fist_R"]==5 and len(stats)==11
    return dict(source=SHA,meshes=len(scene_parts()),vertices=verts,triangles=tris,max_weights=count,keys=stats)


def set_face(blink=0,yaw=0,pitch=0,left=0,right=0):
    rig = bpy.data.objects["Armature"]
    for k,v in dict(eye["weights"](blink,yaw,-pitch),Fist_L=left,Fist_R=right).items():
        rig[k] = v
    rig.update_tag()
    bpy.context.view_layer.update()


def build():
    assert sha256(SOURCE.read_bytes()).hexdigest()==SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    sc.render.fps = 60
    sc.render.fps_base = 1
    sc.frame_start = 1
    sc.frame_set(1)
    rig = runpy.run_path(str(HERE/"trial.py"))["load_rig"]()
    rig["TA10_source"] = SHA
    rig["TA10_trial"] = "FitA_v01 internal only / Fist provisional"
    for name in list(eye["weights"](0,0,0))+["Fist_L","Fist_R"]:
        rig[name] = 0.
        rig.id_properties_ui(name).update(min=-1. if name.startswith("Look") else 0.,max=1.)
    error = eye["join_head"](separate=True)
    for obj in scene_parts():
        bind(obj,rig)
    for obj in list(sc.objects):
        if obj.type=="EMPTY":
            bpy.data.objects.remove(obj,do_unlink=True)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    sc.frame_end = 61
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),relative_remap=False,compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(OUT),load_ui=False,use_scripts=False)
    data = check()
    for t in (.5,1,0):
        set_face(t,15*t,10*t,t,t)
        for obj in scene_parts():
            if obj.data.shape_keys:
                for k in list(obj.data.shape_keys.key_blocks)[1:]:
                    assert abs(k.value-bpy.data.objects["Armature"][k.name])<1.e-5,(obj.name,k.name,k.value)
    data.update(controller_mm=error,rigged_sha256=sha256(OUT.read_bytes()).hexdigest())
    print(data)
    (DIR/"bind.json").write_text(json.dumps(data,indent=2))
    print("TA10 FIT BIND PASS")


if __name__=="__main__":
    build()
