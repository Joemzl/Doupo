"""Count, decode and compare fixed-camera diagnostics. Streaming residency is logged separately."""
from pathlib import Path
from hashlib import sha256
import json,re
import numpy as np
from PIL import Image

lab=Path(__file__).resolve().parents[3]/"Saved/TA10/BWear"
root=lab/"Wear"
def read(p):return json.loads(p.read_bytes())
def pixels(f):
    with Image.open(f) as im:
        return np.asarray(im.convert("RGB")).astype(np.int16)
def delta(a,b):
    x=np.max(abs(a-b),axis=2)
    return dict(p99=float(np.percentile(x,99)),over16=int((x>16).sum()),peak=int(x.max()))
def check(folder,count):
    files=sorted(f for f in (root/folder).glob("*.png") if not f.stem.startswith("Warm"))
    assert len(files)==count
    h=sha256()
    for f in files:
        h.update(f.name.encode())
        h.update(pixels(f).astype(np.uint8).tobytes())
    return [len(files),h.hexdigest()]
def residency(log,expected):
    data={}
    for line in (root/log).read_text(errors="replace").splitlines():
        m=re.search(r"2048x2048 .*?, (\d+)x(\d+) .*?, (PF_\w+), (TEXTUREGROUP_\w+), .+/(T_QY_(?:Portrait|Arms)_\w+)\.",line)
        if m:
            w,h,fmt,group,name=m.groups()
            assert int(w)==int(h)==expected
            data[name]=[int(w),fmt,group]
    assert len(data)==6
    return data
mesh=read(root/"QYTest/Zone02cold.json")
assert mesh==read(root/"QYTest/Zone02first.json")
assert len(mesh["materials"])==5 and len(mesh["maps"])==6
prior=read(root/"QYTest/FaceP1fcold.json")
for k in ("bones","morphs","skeleton","pins"):assert prior[k]==mesh[k]
out=dict(mesh=mesh,bake=read(lab/"Bake02/read.json"),capture={},sample={},stream=residency("mip.log",64),resident=residency("mipFull.log",2048))
for label in ("Bench","Moon08"):
    both=[]
    for arm in ("Reference","Baked"):
        folder=label+arm
        out["capture"][folder]=check(folder,54 if label=="Bench" else 58)
        both.append([{k:v for k,v in row.items() if k!="stats"} for row in read(root/folder/"face.json")])
    assert both[0]==both[1]
out["capture"]["BenchMipFull"]=check("BenchMipFull",130)
p=root/"BenchMipFull"
for name in ("Open0_lit","Arm0_lit","Closed1_lit","Up2_lit","Front","Rear"):
    ref=pixels(p/("Mip0_"+name+".png"))
    out["sample"][name]={tag:delta(ref,pixels(p/(tag+"_"+name+".png"))) for tag in ("Auto","Mip2","Mip3","Mip4")}
assert len(out["capture"])==5
print(out["sample"])
(lab/"Bake02.json").write_text(json.dumps(out,indent=2)+"\n")
