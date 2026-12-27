"""ART-28 1d68f83 / fbd4881 diagnostic head. Offline Blender, no new bones."""
from pathlib import Path
from math import sin, cos, radians
import json
import os
import runpy
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
api = runpy.run_path(str(HERE/"batch.py"))
work = api["WORK"]
stage = api["OUT"]
revision = os.environ.get("TA10_HEAD_EDIT","02")
assert revision in ("01","02")
suffix = "" if revision=="01" else "02"
source = work/("HeadEdit"+suffix)/"HeadStudy.blend"
dest = work/("HeadTrial"+suffix)
sha = "1b245a9ed2a44ad6499d72e1cba1842ed1aa1b37120c4b851263087c05cfea9c" if suffix else "41384f1ebb618c99d95eb49a32f3e8f6b7c69df6e9ab23196b4fa5086cad9b0d"
assert __debug__ and dest.resolve()==dest
# time in 30 Hz frames, blink, gaze Z/X, head Z/X
keys = [(0,0,0,0,0,0),(7,0,0,0,0,0),(10,.5,0,0,0,0),(13,1,0,0,0,0),
        (15,1,0,0,0,0),(20,0,0,0,0,0),(26,0,15,-10,0,0),(31,0,15,-10,0,0),
        (38,0,-15,10,0,0),(42,0,-15,10,0,0),(52,0,-15,-10,38,0),(54,0,-15,-10,38,0),
        (57,.5,-15,-10,38,0),(60,1,-15,-10,38,0),(65,0,-15,-10,38,0),
        (81,0,15,10,-38,0),(84,1,15,10,-38,0),(89,0,15,10,-38,0),
        (99,0,0,0,0,-20),(103,0,0,0,0,-20),
        (112,0,0,0,0,20),(116,0,0,0,0,20),(126,0,0,0,0,0),
        (139,0,15,-10,45,0),(143,1,15,-10,45,0),(147,0,15,-10,45,0),
        (166,0,-15,10,-45,0),(170,1,-15,10,-45,0),(174,0,-15,10,-45,0),
        (188,0,0,0,0,0)]
COUNT = keys[-1][0]*2+1
axes = {(i,j):v for i,row in enumerate(((.04,.26,.05),(.26,.06,.18),(0,.18,.02)))
        for j,v in enumerate(row) if v}
names = {ij:"Look%d%d"%ij for ij in axes}


def drive(t):
    for a,b in zip(keys,keys[1:]):
        if a[0]<=t<=b[0]:
            u = (t-a[0])/(b[0]-a[0])
            return [x+(y-x)*u*u*(3-2*u) for x,y in zip(a[1:],b[1:])]
    raise ValueError(t)


def rot(z,x):
    return Matrix.Rotation(radians(z),3,'Z') @ Matrix.Rotation(radians(x),3,'X')


def weights(blink,z,x,*unused):
    m = rot(z,x)-Matrix.Identity(3)
    return {"Blink":blink,**{names[i,j]:m[i][j]/v for (i,j),v in axes.items()}}


def xyz(collection):
    a = np.empty(3*len(collection),np.float32)
    collection.foreach_get('co',a)
    return a.reshape((-1,3))


def join_head(separate=False):
    objects = bpy.data.objects
    parts = [o for o in bpy.context.scene.objects if o.type=='MESH' and (not separate or o.get('bone')=='head')]
    head = objects["QY_Head_H35"]
    assert len(parts)==(26 if suffix else 24) and len(head.data.vertices)==39883
    eyes = [o for o in parts if o.parent and o.parent.name.startswith("Gaze_")]
    lids = [o for o in parts if o.data.shape_keys]
    assert len(eyes)==12 and len(lids)==8
    for o in lids:
        o.data.shape_keys.key_blocks["Blink"].value = 0
    controls = [objects["Gaze_"+s] for s in "LR"]
    for c in controls:
        c.rotation_mode = "XYZ"
        c.rotation_euler = (0,0,0)
    bpy.context.view_layer.update()
    # Evaluate the original non-uniform parent chains, without decomposing their world scales.
    expected = {}
    for z in (-15,0,15):
        for x in (-10,0,10):
            for c in controls:
                c.rotation_euler = (radians(x),0,radians(z))
            bpy.context.view_layer.update()
            expected[z,x] = {o.name:np.array(o.matrix_world) for o in eyes}
    for c in controls:
        c.rotation_euler = (0,0,0)
    bpy.context.view_layer.update()
    worst = 0
    for o in eyes:
        c = o.parent
        a = np.array(c.matrix_world)
        b = np.linalg.inv(a) @ np.array(o.matrix_world)
        p = xyz(o.data.vertices)
        local = p @ b[:3,:3].T+b[:3,3]
        o.shape_key_add(name="Basis")
        deltas = {}
        for (i,j),v in axes.items():
            delta = np.zeros_like(local)
            delta[:,i] = v*local[:,j]
            key = o.shape_key_add(name=names[i,j],from_mix=False)
            key.slider_min = -1
            key.data.foreach_set("co",(p+delta @ np.linalg.inv(b[:3,:3]).T).astype(np.float32).ravel())
            deltas[i,j] = (xyz(key.data)-p) @ b[:3,:3].T
        for (z,x),pred in expected.items():
            w = weights(0,z,x)
            fitted = local+sum(w[names[ij]]*d for ij,d in deltas.items())
            m = pred[o.name]
            error = (fitted @ a[:3,:3].T+a[:3,3])-(p @ m[:3,:3].T+m[:3,3])
            worst = max(worst,float(np.linalg.norm(error,axis=1).max()*1000))
    assert worst<.002,worst
    if separate:
        return worst
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = head
    for o in parts:
        o.select_set(True)
    head.shape_key_add(name="Basis")
    for name in weights(0,0,0):
        key = head.shape_key_add(name=name,from_mix=False)
        if name!="Blink":
            key.slider_min = -1
    bpy.ops.object.join()
    for c in controls:
        parent = c.parent
        bpy.data.objects.remove(c,do_unlink=True)
        bpy.data.objects.remove(parent,do_unlink=True)
    shapes = head.data.shape_keys.key_blocks
    p = xyz(head.data.vertices)
    counts = {k.name:int((np.linalg.norm(xyz(k.data)-p,axis=1)>1.e-6).sum()) for k in list(shapes)[1:]}
    print("DELTAS",counts,worst,flush=True)
    assert min(counts.values())>1000 and len(counts)==9
    return head,dict(controller_max_mm=worst,vertices=len(p),moved=counts,materials=len(head.data.materials))


def bind(head):
    rig = runpy.run_path(str(HERE/"trial.py"))["load_rig"]()
    head.vertex_groups.clear()
    h = head.vertex_groups.new(name="head")
    n = head.vertex_groups.new(name="neck")
    # Only the central low neck receives soft weights. Jaw and nape tips follow the skull.
    for v in head.data.vertices:
        x,y,z = v.co
        f = min(1,max(0,(1.502-z)/.049))
        r = ((x/.043)**2+((y+.002)/.044)**2)**.5
        f *= max(0,min(1,(1.23-r)/.2))
        f = f*f*(3-2*f)
        if f>0:
            n.add([v.index],f,"REPLACE")
        if f<1:
            h.add([v.index],1-f,"REPLACE")
    head.modifiers.new("QY_01","ARMATURE").object = rig
    return rig


def animate(rig,head):
    sc = bpy.context.scene
    sc.render.fps = 60
    sc.render.fps_base = 1
    sc.frame_start,sc.frame_end = 1,COUNT
    bone = rig.pose.bones["head"]
    basis = bone.bone.matrix_local.to_3x3()
    rows = []
    for j in range(COUNT):
        state = drive(j/2)
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (basis.inverted() @ rot(*state[3:]) @ basis).to_quaternion()
        bone.keyframe_insert("rotation_quaternion",frame=j+1)
        values = weights(*state)
        for name,w in values.items():
            k = head.data.shape_keys.key_blocks[name]
            k.value = w
            assert abs(k.value-w)<1.e-5
            k.keyframe_insert("value",frame=j+1)
        rows.append(values)
    sc.frame_set(1)
    return rows


def prepare():
    assert api["digest"](source)==sha
    dest.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    head,stats = join_head()
    rig = bind(head)
    rows = animate(rig,head)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 4
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = sc.render.resolution_y = 480
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_persistent_data = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/"Trial.blend"),relative_remap=False)
    (dest/"keys.json").write_text(json.dumps(dict(stats=stats,rows=rows,keys=keys,source=sha)))
    print("HEAD PREP PASS")


def movie():
    bpy.ops.wm.open_mainfile(filepath=str(dest/"Trial.blend"),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    sc.frame_step = 2
    frames = Path(os.environ.get("TA10_FRAMES",dest/"Frames")).resolve()
    assert frames.is_relative_to(work)
    sc.render.filepath = str(frames)+"/"
    bpy.ops.render.render(animation=True)
    print("HEAD FILM PASS")


def export():
    assert not stage.exists() and stage.is_relative_to(work)
    stage.mkdir(parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest/"Trial.blend"),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    head = bpy.data.objects["QY_Head_H35"]
    rig = bpy.data.objects["Armature"]
    sc.frame_set(1)
    turn = Matrix.Rotation(radians(90),4,'Z') @ Matrix.Scale(100,4)
    rig.data.transform(turn)
    head.data.transform(turn,shape_keys=True)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='OBJECT')
    sc.unit_settings.scale_length = .01
    bpy.context.view_layer.update()
    pos = lambda:{p.name:[p.head.x,-p.head.y,p.head.z] for p in rig.pose.bones}
    ref = json.loads((dest/"keys.json").read_text())
    assert ref["source"]==sha and len(rig.data.bones)==22
    ref.update(take="HEAD",rest=pos(),parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones})
    api["save"](rig,"SK_TA10_Head",head)
    clips = []
    for j in range(COUNT):
        sc.frame_set(j+1)
        clips.append(pos())
    sc.frame_set(1)
    api["save"](rig,"A_TA10_Head")
    ref.update(clip=dict(seconds=(COUNT-1)/60,steps=COUNT-1,poses=clips,contact=-1))
    (stage/"reference.json").write_text(json.dumps(ref,allow_nan=False))
    for d in ("Content","Config"):
        (stage/d).mkdir()
    plugins = [dict(Name=n,Enabled=True) for n in ("PythonScriptPlugin","EditorScriptingUtilities")]
    (stage/"QYTest.uproject").write_text(json.dumps(dict(FileVersion=3,EngineAssociation="5.8",Plugins=plugins)))
    print("TA10 HEAD FBX PASS")


if __name__=="__main__":
    {"prepare":prepare,"movie":movie,"export":export}[sys.argv[-1]]()
