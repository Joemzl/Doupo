"""Test visibility at critical points on the pre-export mesh using UE-compressed poses."""
from pathlib import Path
import runpy,json,bpy,os
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="check")
p["hem_release"]()
d,w=p["data"],p["work"]
poses=json.loads((w/"Circle/c3poses.json").read_bytes())
for k in poses:
    d["tracks"][k[5:]]=(.5 if k.endswith("066") else .4,None)
d["readback"](poses)
d["readback"](json.loads((w/"Hem12/c3poses.json").read_bytes()))
# Both 0.28 s exports include additional non-uniform keys. Use exact 120 Hz instants through 8/30.
for label,source in (("DodgeBack",json.loads((w.parent/"TrialB/C3/c3poses.json").read_bytes())),("Dodge",d["cold"])):
    key="A_QY_"+label
    d["tracks"][label]=(32/120,None)
    d["readback"]({key:{str(round(i/120,9)):source[key][str(round(i/120,9))] for i in range(33)}})
pairs=[("QY_"+a,"QY_"+b) for a,b in (("Tail_L","Trouser_L"),("FrontFlap","Trouser_R"),("FrontFlap","Trouser_L"),("FrontFlap","BackFlap"))]
out={}
def probe(label):
    weights=d["drive"]()
    rows={a:v for a,v in d["visible"](pairs).items() if v["segments"]}
    out[label]=dict(weights=weights,contacts=rows)
    print(label,rows,flush=True)
for r in (66,82):
    for i in (0,15,40,45):
        u=i/(60 if r==66 else 54)
        row=d["blend"](d["at"]("CircleR066",.5*u),d["at"]("CircleR108",.4*u),(r-66)/42)
        for name,(q,pos) in row.items():
            bone=p["bones"][name]
            bone.rotation_quaternion=q
            bone.location=pos
        d["fit"]["set_face"](0,0,0,.58,.58)
        probe(f"R{r}_{i}")
for n in [*range(72,82),*range(672,680),69]:
    if n==69:d["move"]("DodgeBack",5/24)
    else:
        t,dodge,axis=p["angles"](n)
        p["pose"](t,dodge)
    probe(str(n))
(w/("probepants05.json" if os.getenv("TA10_HEM05")=="1" else "probepants.json" if os.getenv("TA10_PANTS")=="1" else "probe04.json")).write_text(json.dumps(out,indent=1))
