"""Offline, signed Bake05A client frames and logged normal streaming. No capture generation."""
from pathlib import Path
from hashlib import sha256
import re,json
import numpy as np
from PIL import Image
base=Path(__file__).resolve().parents[3]
lab=base/"Saved/TA10"
cl=base.parent/"CL-12/Saved"
run="6dea8b9805524bd2b6c973db99ca9cb6"
shots=cl/"CL12/Bake05A"
proof=(shots/"Run.txt").read_text()
def digest(p):return sha256(p.read_bytes()).hexdigest()
for n,count,p in (("CL05",74,lab/"CL05/CL05.sha256"),("Moonlit",36,base.parent/"ENV-03/Handoff/ENV03/VeilD/Moonlit.sha256")):
    other=cl/f"CL12/CL05/{n}.sha256"
    def parse(src):
        items=[row.split() for row in src.read_text(encoding="utf-8-sig").splitlines() if row.strip()]
        assert len(items)==count==len({r[1] for r in items})
        return {k:v for v,k in items}
    assert parse(p)==parse(other)
    for k,v in parse(p).items():
        assert k.startswith("Content/Doupo/") and ".." not in k and digest((other.parent if n=="CL05" else cl/"CL12/UE08")/k)==v
    p=other
    assert f"M1TrialPackages run={run} name={n} count={count} sha256={digest(p)}" in proof
assert "M1EngineExit mode=Shots code=0" in proof and "build=d555ab2" in proof
log=cl/f"M1/Shots-30-{run}.log"
rows=re.findall(r"M1Texture run="+run+r" frame=(\d+) slot=(\d) stream=1 name=\S+\.T_QY_05_(\w+)_(BaseColor|Normal|ORM) full=2048x2048 resident=(\d+)/12 top=(\d+)x(\d+)",log.read_text(errors="replace"))
levels={}
for t,slot,atlas,k,m,w,h in rows:
    assert int(w)==int(h)==2**(int(m)-1) and atlas==("Portrait","Arms")[int(slot)]
    bucket=levels.setdefault(int(t),{})
    assert (atlas,k) not in bucket
    bucket[atlas,k]=int(w)
assert levels and min(levels)==0 and all(len(b)==6 for b in levels.values())
def measure(path,boxes):
    a=np.asarray(Image.open(path).convert("RGB"))
    assert a.shape==(720,1280,3)
    result={}
    for key,(x,y,u,v) in boxes.items():
        crop=a[y:v,x:u]
        luma=crop@[.2126,.7152,.0722]
        result[key]=dict(rgb=crop.mean((0,1)).round(2).tolist(),Y=float(luma.mean().round(2)),p10_90=np.percentile(luma,[10,90]).round(1).tolist())
    return result
# Pixel coordinates on the fixed 30 Hz frame 30, half-open rectangles, LDR display values.
boxes=dict(floor=[575,425,620,475],hair=[483,323,509,343],crown=[490,315,508,321],
           shoulder=[473,370,492,379],back=[489,376,509,391],waist=[488,399,509,413],
           hem=[483,433,514,448],leg=[478,462,490,482],belt=[493,418,506,421],tail=[469,452,473,465])
snap=shots/"Run/M1_00030.png"
evidence=dict(run=run,build="d555ab2",log=digest(log),frame_sha={j:digest(shots/f"Run/M1_{j:05d}.png") for j in (0,1,15,30)},
              times=sorted(levels),resident={f"{n}_{k}":sorted({v[n,k] for v in levels.values()}) for n,k in levels[0]},
              boxes_f30=boxes,f30=measure(snap,boxes))
print(len(levels),min(levels),max(levels),evidence["resident"])
print(evidence["f30"])
(lab/"Bake05A.json").write_text(json.dumps(evidence,indent=2)+"\n")
