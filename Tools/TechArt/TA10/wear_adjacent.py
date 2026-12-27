"""Check both slit facings against Hem05 on the reimported 12 degree track and the side cycle."""
from pathlib import Path
import runpy,bpy,json
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="dense")
assert p["revision"]()=="f"
p["hem_release"]()
d,w=p["data"],p["work"]
poses=json.loads((w/"Pass/c3poses.json").read_bytes())
for k in poses:d["tracks"][k[5:]]=(.4,None)
d["readback"](poses)
d["readback"](json.loads((w/"Hem12/c3poses.json").read_bytes()))
result={}
for label,n,t in ([("Run",i,(28+12+i/4)/120) for i in range(65)]+
                  [("PassSide"+side,i,i/120) for side in "LR" for i in range(48)]):
    if label=="Run":
        p["pose"](t)
    else:
        d["move"](label,t)
        d["fit"]["set_face"](0,0,0,.58,.58)
        d["drive"]()
    pairs=[("QY_FrontFlap","QY_"+x) for x in ("Facing_L","FacingRear_L","Trouser_L","Trouser_R","BackFlap")]
    pairs.extend([("QY_Lining_L","QY_"+x) for x in ("FrontFlap","BackFlap","Trouser_L","Tail_L")])
    pairs.append(("QY_Tail_L","QY_Trouser_L"))
    result.setdefault(label,{})[n]={k:v for k,v in d["visible"](pairs).items() if v["segments"]}
(w/"adjacent05.json").write_text(json.dumps(result,indent=1))
for name,frames in result.items():
    for pair in sorted(set().union(*(d.keys() for d in frames.values()))):
        data=[r[pair] for r in frames.values() if pair in r]
        print(name,pair,len(data),max(q["segments"] for q in data),sum(q["player"]>0 for q in data))
