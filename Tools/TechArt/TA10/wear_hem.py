"""PM-28 verify Hem04 and the two approved compressed actions on both hands and sleeves."""
from pathlib import Path
import os
import bpy,json,runpy
from mathutils.bvhtree import BVHTree
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="hem")
p["hem_release"]()
d=p["data"]
w=p["work"]
d["readback"]({"A_QY_"+k:d["cold"]["A_QY_"+k] for k in ("RunLeft","RunRight","RunBack")})
def hits():
    dep=bpy.context.evaluated_depsgraph_get()
    tree=lambda k: BVHTree.FromObject(p["obj"][k],dep)
    cloth={k:tree("QY_"+k) for k in ("FrontFlap","BackFlap","Facing_L","FacingRear_L","Tail_L","Lining_L","Belt","Tunic","Trouser_L","Trouser_R","Head_H35")}
    result={}
    for s in "LR":
        for k in ["QY_Palm_"+s,"QY_Cuff_"+s,"QY_Forearm_"+s]+["Digit_"+j+"_"+s for j in ("Thumb","Index","Middle","Ring","Pinky")]:
            hand=tree(k)
            a={m:n for m,b in cloth.items() if (n:=len(hand.overlap(b)))}
            if a:result[k]=a
    return result
out={}
for angle in (("12",) if os.getenv("TA10_SIDEFIT")=="1" else ("14","12")):
    d["readback"](json.loads((w/("Hem"+angle)/"c3poses.json").read_bytes()))
    report={}
    for i in range(157):
        d["move"]("Run",i/120)
        d["drive"]()
        a=hits()
        if a:report[str(i)]=a
    out[angle]={"straight":report}
    print(angle,"start/stop",len(report),flush=True)
    for k in ("RunLeft","RunRight","RunBack"):
        report={}
        for i in range(73):
            t=.6*i/72
            for j,u in enumerate((i/72,.5,1-i/72)):
                row=d["blend"](d["at"]("Run",t),d["at"](k,t),u)
                for name,(q,pos) in row.items():
                    bone=p["bones"][name]
                    bone.rotation_quaternion=q
                    bone.location=pos
                d["fit"]["set_face"](0,0,0,.58,.58)
                d["drive"]()
                a=hits()
                if a:report[f"{i}/{j}"]=a
        out[angle][k]=report
        print(angle,k,len(report),flush=True)
        (w/("pantsue05.json" if os.getenv("TA10_HEM05")=="1" else "pantsue.json" if os.getenv("TA10_PANTS")=="1" else "hem04ue.json")).write_text(json.dumps(out,indent=1))
