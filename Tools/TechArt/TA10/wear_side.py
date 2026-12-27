"""FreeSide only. Reproject cold UE60 transforms, nlerp/slerp midpoints separately."""
from pathlib import Path
import bpy,runpy,json,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="side")
p["hem_release"]()
d,w=p["data"],p["work"]
second=os.getenv("TA10_PASS")=="1"
poses=json.loads((w/("Pass" if second else "Side")/"c3poses.json").read_bytes())
for label in poses:
    d["tracks"][label[5:]]=(.4,None)
d["readback"](poses)
def tree(name):
    return BVHTree.FromObject(p["obj"][name],bpy.context.evaluated_depsgraph_get())
report={}
for k,sign in (("FreeSideL",-1),("FreeSideR",1)):
    if second:k=k.replace("Free","Pass")
    rows=[]
    for j in range(49):
        d["move"](k,j/120)
        d["fit"]["set_face"](0,0,0,.58,.58)
        d["drive"]()
        dep=bpy.context.evaluated_depsgraph_get()
        foot="_r" if j%48<24 else "_l"
        pt=sum((p["bones"][a+foot].head for a in ("foot","ball")),Vector())*50-Vector((sign*j*5,0,0))
        if j%24==0:
            anchor=pt
        a,b=tree("QY_Trouser_R"),tree("QY_Trouser_L")
        front=tree("QY_FrontFlap")
        tail=tree("QY_Tail_L")
        z=min(min(p["arr"](p["obj"]["QY_Boot_"+s].evaluated_get(dep).data.vertices,"co",3)[:,2]) for s in "RL")
        rows.append(dict(sole=float(z)*100,drift=(pt-anchor).xy.length if j%24<=12 else 0,
              boots=len(tree("QY_Boot_R").overlap(tree("QY_Boot_L"))),trousers=len(a.overlap(b)),
              front=len(front.overlap(a))+len(front.overlap(b)),tail=len(tail.overlap(b))))
    out={name:max(r[name] for r in rows) for name in rows[0]}
    out["sole"]=min(r["sole"] for r in rows)
    out["local_translation_seam_cm"]=max((d["at"](k,0)[n][1]-d["at"](k,.4)[n][1]).length for n in p["bones"].keys())*100
    report[k]=out
    print(k,out,flush=True)
(w/("pass0305.json" if os.getenv("TA10_HEM05")=="1" else "pass03.json" if second else "side03.json" if os.getenv("TA10_PANTS")=="1" else "side02.json")).write_text(json.dumps(report,indent=2))
