"""Package the one material override only after cold verification of its two targets."""
from pathlib import Path
from hashlib import sha256
import json
from PIL import Image
import numpy as np
base=Path(__file__).resolve().parents[3]
lab=base/"Saved/TA10"
stage=lab/"BWear/Wear"
proof=stage/"Bake05UE08"
pack=lab/"CL05P2"
orig=lab/"CL05"
def digest(p):return sha256(p.read_bytes()).hexdigest()
manifest=orig/"CL05.sha256"
assert digest(manifest)=="17f3ef32838ab6b6d13f26b0b8ad08ea820faf35e19e94be11a9a49b667862bb"
files={k:h for h,k in (r.split() for r in manifest.read_text().splitlines())}
assert len(files)==74
for k,h in files.items():assert digest(orig/"QYTest"/k)==h
key="Content/Doupo/Characters/XiaoYan/Teen/QingYi/M_QY_05_Cloth.uasset"
mat=stage/"QYTest"/key
log=(stage/"MoonCold.log").read_text(errors="replace")
assert "Success - 0 error(s)" in log and log.count("P2 CLOTH "+digest(mat))==2
assert "Failed to compile" not in log and "missing input" not in log
assert digest(mat)!=files[key]
for k,h in files.items():
    if k!=key and Path(k).name.startswith(("T_QY","M_QY")):assert digest(stage/"QYTest"/k)==h
def rgb(e,v):return np.asarray(Image.open(proof/e/(v+".png")).convert("RGB"),int)
metrics={}
for v in ("Back","Front","Open0_lit","Down2_lit","Color","FrontColor","Normal","Base"):
    a,b=(rgb(n,v) for n in ("MoonRef","MoonCold"))
    d=np.abs(a-b).max(2)
    metrics[v]=[int(np.sum(d>0)),int(np.sum(d>3)),int(d.max())]
    if "Color" in v:assert not d.any()
    if v=="Normal":
        for name,x,y,x1,y1 in (("waist",560,170,720,300),("tail",410,430,555,680)):
            metrics[name]=int((d[y:y1,x:x1]>0).sum())
            assert metrics[name]>0,(name,metrics)
assert json.loads((proof/"MoonCold/check.json").read_bytes())["face"]==71
def write(p,b):
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.exists():assert p.read_bytes()==b
    else:p.write_bytes(b)
write(pack/key,mat.read_bytes())
files[key]=digest(pack/key)
write(pack/"CL05P2.sha256","".join(f"{v}  {k}\n" for k,v in files.items()).encode())
print(metrics)
print(files[key],digest(pack/"CL05P2.sha256"))
write(pack/"check.json",(json.dumps(dict(material=files[key],sha=digest(pack/"CL05P2.sha256"),metrics=metrics),indent=2)+"\n").encode())
