"""B03b fit evidence on the UE-compressed cycle. Use TA10_PANTS=1 only."""
import os,runpy,bpy,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
assert os.getenv("TA10_PANTS")=="1"
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="fit")
p["hem_release"]()
d,w=p["data"],p["work"]
poses=json.loads((w/"Pass/c3poses.json").read_bytes())
for k in poses:d["tracks"][k[5:]]=(.4,None)
d["readback"](poses)
pairs=[("QY_Tail_L","QY_Trouser_L"),("QY_FrontFlap","QY_Trouser_L"),("QY_FrontFlap","QY_Trouser_R")]
out={}
for k in ("PassSideL","PassSideR"):
    report={}
    for j in range(48):
        d["move"](k,j/120)
        d["fit"]["set_face"](0,0,0,.58,.58)
        weights=d["drive"]()
        dep=bpy.context.evaluated_depsgraph_get()
        def tree(n):return BVHTree.FromObject(p["obj"][n],dep)
        active=[(a,b) for a,b in pairs if tree(a).overlap(tree(b))]
        if not active:continue
        report[j]=dict(weights=weights,hits=d["visible"](active))
    out[k]=report
    print(k,len(report),flush=True)
(w/"PassView.json").write_text(json.dumps(out,indent=1))
