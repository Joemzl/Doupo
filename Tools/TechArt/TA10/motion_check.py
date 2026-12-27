"""Blender 5.3: verify one or more action libraries on the released bare rig."""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Matrix

api = runpy.run_path(str(Path(__file__).with_name("publish.py")))
FILE = api["FILE"]
BASE = api["BASE"]
I = Matrix.Identity(4)


def error(a,b):
    return max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br))


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    sc = bpy.context.scene
    source = sc.objects["Armature"]
    assert sc.render.fps/sc.render.fps_base == 60 and sc.unit_settings.scale_length == 1
    assert source.type == 'ARMATURE' and not source.parent and not source.constraints
    assert not source.animation_data or not (source.animation_data.nla_tracks or source.animation_data.drivers)
    with bpy.data.libraries.load(str(FILE),link=False) as (_, lib):
        lib.objects = ["Armature"]
    target, = lib.objects
    sc.collection.objects.link(target)
    assert api["rows"](source) == api["rows"](target), "rest mismatch"
    for bone in source.pose.bones:
        assert not bone.constraints, "bake constraints first"
    report = {}
    assert source.data.pose_position=="POSE" and len(bpy.data.actions)
    for action in bpy.data.actions:
        assert len(action.slots)==1, action.name
        start,end = action.frame_range
        assert end>start and abs(start-1)<1e-4, (action.name,start,end)
        duration = float(action.get("duration_s",(end-start)/60))
        assert duration>0 and abs((end-start)-60*duration)<.01, (action.name,start,end,duration)
        steps = max(1,round(60*duration))
        for obj in (source,target):
            for p in obj.pose.bones:
                p.matrix_basis = I
            ad = obj.animation_data_create()
            ad.action = action
            ad.action_slot = action.slots[0]
        first = None
        peak = max_scale = root = 0.
        low = [float("inf")]*2
        for j in range(steps+1):
            t = start+(end-start)*j/steps
            sc.frame_set(int(t), subframe=t-int(t))
            pose = target.pose.bones
            root = max(root,error(target.matrix_world,I),error(source.matrix_world,I),error(pose["root"].matrix_basis,I))
            for p in pose:
                assert all(math.isfinite(x) for m in (p.matrix,source.pose.bones[p.name].matrix)
                           for row in m for x in row)
                peak = max(peak,error(p.matrix,source.pose.bones[p.name].matrix))
                max_scale = max(max_scale,*(abs(v-1) for v in p.scale))
            if first is None:
                first = {p.name:p.matrix.copy() for p in pose}
            for i,side in enumerate("lr"):
                low[i] = min(low[i],pose["foot_"+side].head.z*100)
        seam = max(error(p.matrix,first[p.name]) for p in pose)
        assert max(peak,root,max_scale)<1e-5, (action.name,peak,root,max_scale)
        if action.name in {"A_QY_Idle","A_QY_Run","A_QY_RunLeft","A_QY_RunRight","A_QY_RunBack"}:
            assert seam<1e-4, (action.name,seam)
        report[action.name] = dict(seconds=round(duration,6), samples=steps+1,
            endpoint_matrix_delta=round(seam,7), pose_matrix_delta=peak,
            root_matrix_delta=root, scale_delta=max_scale,
            min_ankle_cm=[round(x,4) for x in low])
        print("TA10 motion",action.name,steps+1,peak)
    return dict(file=path.name,sha256=api["sha256"](path.read_bytes()).hexdigest(),actions=report)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("checks require assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path, nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert api["sha256"](FILE.read_bytes()).hexdigest()==json.loads(api["MANIFEST"].read_text())["sha256"]
    files = [check(p.resolve()) for p in args.inputs]
    output = BASE/"Saved/TA10/motion.json"
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(files,indent=2)+"\n",encoding="utf8")
    print("TA10 ACTIONS PASS",sum(len(x["actions"]) for x in files))
