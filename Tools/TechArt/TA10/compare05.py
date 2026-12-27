"""Read-only CL-12 captures. Measure identical pixels in bounded regions, not a global diff."""
from pathlib import Path
from hashlib import sha256
from PIL import Image
import json,numpy as np
base=Path(__file__).resolve().parents[3]
lab=base/"Saved/TA10"
cl=base.parent/"CL-12/Saved/CL12"
pins=[("Bake05B","d4fd5aa","CL05",("31bd3ae6","0cfdb459","f3c4989a")),("Bake05P2","797bf4f","CL05P2",("1530d5ba","8d9753d6","eaf62c0d"))]
out={}
def digest(p):return sha256(p.read_bytes()).hexdigest()
for d,build,variant,ids in pins:
    out[d]={}
    for run,prefix,num in zip(("Run","Turn","Six"),ids,(23,22,88)):
        proof=(cl/d/(run+".txt")).read_text()
        token=proof.split("run=")[1].split()[0]
        assert token.startswith(prefix) and f"build={build}" in proof and "dirty=0" in proof
        assert f"name={variant} count=74 sha256="+digest(lab/variant/(variant+".sha256")) in proof
        assert "name=Moonlit count=36 sha256=de3f070829eb17c3fb50d48a014295c1fed49c72d8fb3f40ce0eb96f572a0c65" in proof
        assert "M1EngineExit" in proof and "code=0" in proof
        pics=sorted((cl/d/run).glob("M1_*.png"))
        assert len(pics)==num
        for p in pics:
            with Image.open(p) as image:
                image.load()
                assert image.size==(1280,720)
        out[d][run]=dict(run=token,n=num,ordered_digest=sha256(''.join(p.name+digest(p) for p in pics).encode()).hexdigest())
        assert {p.name for p in pics}=={p.name for p in (cl/"Bake05B"/run).glob("M1_*.png")}
def data(index,group,i):
    return np.asarray(Image.open(cl/pins[index][0]/group/f"M1_{i:05d}.png").convert("RGB"),int)
def compare(group,i,rect,low=True):
    x,y,x1,y1=rect
    a,b=[data(j,group,i)[y:y1,x:x1]@[.2126,.7152,.0722] for j in (0,1)]
    mask=(a>=1)&(a<=5) if low else np.ones(a.shape,bool)
    result=dict(rect=rect,n=int(mask.sum()),mean=[round(float(s.mean()),2) for s in (a,b)])
    if mask.any():
        result.update(matched=[round(float(s[mask].mean()),2) for s in (a,b)],gain=float(np.median((b-a)[mask]).round(2)),target=int(((b>=8)&(b<=12)&mask).sum()))
    return result
out["Run"]={}
for k,i,r in (("waist",104,[540,395,553,414]),("waist",189,[525,388,546,405]),("waist",290,[514,388,538,407]),("ribbon",189,[505,436,515,458]),("ribbon",290,[491,445,503,469]),("back",30,[473,370,492,379]),("tail",30,[469,452,473,465])):
    v=compare("Run",i,r,i!=30)
    out["Run"][k+str(i)]=v
    print(k,i,v)
(lab/"CL05P2/client.json").write_text(json.dumps(out,indent=2)+"\n")
