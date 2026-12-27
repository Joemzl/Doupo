"""Run all 63 compressed protocol clips on the rebuilt Body04, comparing only the replaced hem."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy,runpy,json,os
here=Path(__file__).resolve().parent
body=runpy.run_path(str(here/"body04.py"),run_name="body")
assembly=os.getenv("TA10_ASSEMBLY")=="1"
p,prior=body["verify"](save=False)
d,obj=p["data"],p["obj"]
flap=obj["QY_BackFlap"]
old=flap.copy()
old.data=prior
bpy.context.collection.objects.link(old)
root=body["home"].parent/("Assembly04" if assembly else "Stage4")/"QYTest"
poses=json.loads((root/"poses.json").read_bytes())
refs=json.loads((root/"cold.json").read_bytes())["clips"]
assert set(poses)==set(refs) and len(poses)==63
ue,axis,bones=d["ue"],d["to_bl"],p["bones"]
rest={b.name:ue(d["cold"]["rest"][b.name]).inverted()@axis.inverted()@b.bone.matrix_local for b in bones}
summary={}
for name,frames in poses.items():
    clip=refs[name]
    result={}
    for t,pose in frames.items():
        world={k:axis@ue(v)@rest[k] for k,v in pose.items()}
        for b in bones:
            v=world[b.name]
            if b.parent:v=b.parent.bone.matrix_local@world[b.parent.name].inverted()@v
            m=b.bone.matrix_local.inverted()@v
            b.rotation_quaternion=m.to_quaternion()
            b.location=m.translation
        p["data"]["fit"]["set_face"](0,0,0,.58,.58)
        d["drive"]()
        for k in flap.data.shape_keys.key_blocks:old.data.shape_keys.key_blocks[k.name].value=k.value
        bpy.context.view_layer.update()
        dep=bpy.context.evaluated_depsgraph_get()
        tree=lambda o:BVHTree.FromObject(o,dep)
        a,b=tree(old),tree(flap)
        parts={key:tree(obj["QY_"+key]) for key in ("Trouser_L","Trouser_R","Tail_L","Lining_L","FrontFlap")}
        for side in "LR":
            for key in ["QY_Palm_"]+["Digit_"+s+"_" for s in ("Thumb","Index","Middle","Ring","Pinky")]:
                parts[key+side]=tree(obj[key+side])
        hits={k:[len(a.overlap(v)),len(b.overlap(v))] for k,v in parts.items()}
        result[t]={k:v for k,v in hits.items() if any(v)}
    summary[name]=result
    print(name,len(result),sum(any(y>x for x,y in r.values()) for r in result.values()),flush=True)
(body["home"]/("assembly_motion.json" if assembly else "motion.json")).write_text(json.dumps(summary))
