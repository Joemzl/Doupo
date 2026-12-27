"""FitB and Circle: compressed UE world frames mapped back to QY_01, no gameplay displacement."""
from pathlib import Path
import bpy,runpy,json,math
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np
import sys,os
updated = "--hem04" in sys.argv
if updated:
    study = runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="circle")
    study["hem_release"]()
    d = study["data"]
else:
    d = runpy.run_path(str(Path(__file__).with_name("wear_check.py")),run_name="circle")
w,obj,rig,tracks,at,blend,fit = [d[k] for k in ("work","obj","rig","tracks","at","blend","fit")]
poses = json.loads((w/"Circle/c3poses.json").read_bytes())
for k in poses:
    tracks[k[5:]] = (.5 if k.endswith("066") else .4,None)
d["readback"](poses)
results = {}
check = updated and os.getenv('TA10_LINER')=='1'
hand_hits = {}
for sign,prefix in ((1,"CircleR"),(-1,"CircleL")):
    for r in (66,82,95,108):
        f = (r-66)/42
        seconds = .50-.10*f
        n = {66:60,82:54,95:48,108:48}[r]
        checks = []
        for j in range(n+1):
            u = j/n
            row = blend(at(prefix+"066",.5*u),at(prefix+"108",.4*u),f)
            for name,(q,p) in row.items():
                rig.pose.bones[name].rotation_quaternion = q
                rig.pose.bones[name].location = p
            fit["set_face"](0,0,0,.58,.58)
            d["drive"]()
            dep = bpy.context.evaluated_depsgraph_get()
            def tree(label):
                return BVHTree.FromObject(obj["QY_"+label],dep)
            shoes = ["Boot_L","Boot_R"]
            boot = [obj["QY_"+k].evaluated_get(dep).data for k in shoes]
            z = min(float(d["state"]["arr"](m.vertices,"co",3)[:,2].min()) for m in boot)*100
            pants = [tree("Trouser_"+s) for s in "LR"]
            skirts = [tree(k) for k in ("FrontFlap","BackFlap","Facing_L","FacingRear_L","Tail_L")]
            hits = {s+"/"+k:count for s,a in zip("LR",pants) for k,b in zip(("front","rear","edge","backEdge","tail"),skirts) if (count:=len(a.overlap(b)))}
            if check:
                for side in "LR":
                    for label in ("QY_Palm_","QY_Forearm_","QY_Cuff_","Digit_Thumb_","Digit_Index_","Digit_Middle_","Digit_Ring_","Digit_Pinky_"):
                        arm=BVHTree.FromObject(obj[label+side],dep)
                        for cloth,part in zip(skirts,("front","back","facing","rear_facing","tail")):
                            if (count:=len(arm.overlap(cloth))):
                                hand_hits.setdefault(prefix+str(r),[]).append((j,label+side,part,count))
            yaw = sign*u*seconds*math.pi
            stride = Vector((r-r*math.cos(yaw),r*math.sin(yaw),0))
            leg = "r" if u<.5 else "l"
            age = u if u<.5 else u-.5
            anchors = []
            for k in ("foot_","ball_"):
                p = rig.pose.bones[k+leg].head
                anchors.append(stride+Matrix.Rotation(-yaw,3,'Z')@Vector((-100*p.y,-100*p.x,100*p.z)))
            if age<1.e-6:
                begin = anchors
            error = max((a-b).xy.length for a,b in zip(anchors,begin)) if age<1/3+1.e-6 else 0
            checks.append(dict(i=j,foot=leg,drift=round(error,5),z=round(z,5),shoes=len(tree(shoes[0]).overlap(tree(shoes[1]))),panels=hits))
        info = dict(samples=n+1,feet={s:max(a["drift"] for a in checks if a["foot"]==s) for s in "rl"},
                    sole=min(a["z"] for a in checks),boot=max(a["shoes"] for a in checks),
                    outer={a["i"]:a["panels"] for a in checks if a["panels"]})
        results[prefix+str(r)] = info
        print(prefix,r,info,flush=True)
if check:
    (w/"circle_hands05.json").write_text(json.dumps(hand_hits,indent=1))
(w/("steppants05.json" if os.getenv("TA10_HEM05")=="1" else "steppants.json" if updated and os.getenv("TA10_PANTS")=="1" else "step04.json" if updated else "step.json")).write_text(json.dumps(results,indent=1))
