"""Compressed idle-free PassSide to Hem12 blends before client floor IK."""
from pathlib import Path
import json,runpy,bpy,os
from mathutils.bvhtree import BVHTree
assert os.getenv("TA10_PANTS")=="1"
study=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="mix")
study["hem_release"]()
d,w=study["data"],study["work"]
poses=json.loads((w/"Pass/c3poses.json").read_bytes())
for key in poses:d["tracks"][key[5:]]=(.4,None)
d["readback"](poses)
d["readback"](json.loads((w/"Hem12/c3poses.json").read_bytes()))
result={}
for side in "LR":
    out=dict(samples=0,boot=[],legs=[],min_knee_cm=999)
    for i in range(48):
        u=i/48
        a,b=d["at"]("PassSide"+side,u*.4),d["at"]("Run",((u-1/24)%1)*.6)
        for t in (.0625,.125,.1875,.25,.3125,.375,.4375,.5,.625,.75,.875):
            for name,(q,x) in d["blend"](a,b,t).items():
                bone=study["bones"][name]
                bone.rotation_quaternion=q
                bone.location=x
            bpy.context.view_layer.update()
            d["drive"]()
            dep=bpy.context.evaluated_depsgraph_get()
            for label,prefix in (("boot","QY_Boot_"),("legs","QY_Trouser_")):
                l,r=(BVHTree.FromObject(study["obj"][prefix+s],dep) for s in "LR")
                count=len(l.overlap(r))
                if count:out[label].append([i,t,count])
            out["samples"]+=1
            out["min_knee_cm"]=min(out["min_knee_cm"],(study["bones"]["calf_l"].head-study["bones"]["calf_r"].head).length*100)
    result[side]=out
    print(side,out["samples"],len(out["boot"]),len(out["legs"]),out["min_knee_cm"],flush=True)
(w/("passblend05.json" if os.getenv("TA10_HEM05")=="1" else "passblend.json")).write_text(json.dumps(result,indent=1))
