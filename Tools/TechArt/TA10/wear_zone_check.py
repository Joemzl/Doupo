from pathlib import Path
import numpy as np
from PIL import Image
from hashlib import sha256
import json
root=Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear"
def rgb(d,key):
    with Image.open(root/d/(key+".png")) as im:return np.asarray(im.convert("RGB"),int)
def roi(d):return rgb(d,"Down2_lit")[514:550,412:466]
ref=roi("Moon08ReferenceSync")
out={}
for d in ["Chin04Reference","Chin04Normals","Moon08BakedSync"]+[group+"/Mip"+n for group in ("Bake03UE08","Bake03Jaw") for n in ("0","3","4")]:
    rows=json.loads((root/d/"face.json").read_bytes())
    for r in rows:
        assert r["readback"]==r["blink"]
        assert sha256((root/d/(r["name"]+".png")).read_bytes()).hexdigest()==r["sha256"]
    hist=[]
    for j in range(3):
        for mode in ("lit","base"):
            win=[rgb(d,pose+str(j)+"_"+mode)[285:425,180:590] for pose in ("Open","Half","Closed","Reopen")]
            a,b,c=[int((np.abs(x-win[0]).max(2)>15).sum()) for x in win[1:]]
            assert 300<a<b and c<50,(d,a,b,c)
            hist.append([a,b,c])
    val=float(abs(roi(d)-ref).mean())
    print(d,round(val,3))
    out[d]=dict(eye=hist,chin=round(val,4),shots=len(rows))
p="Tail03Mask"
sign=rgb(p,"Sign")
mask=(sign[:,:,0]>100)&(sign[:,:,1]<5)
mask[:425,:]=False
mask[670:,:]=False
mask[:,560:]=False
mask[:,:420]=False
def measure(c):
    return [np.median(c,axis=0).tolist(),np.round(c.mean(axis=0),2).tolist()]
for k in ("Back","Tail46","Tail52","Tail58","Tail64","Tail70","Restored"):
    img=rgb(p,k)
    out[k]=dict(tail=measure(img[mask]),belt=measure(img[337:355,628:682].reshape(-1,3)),pants=measure(img[643:690,580:622].reshape(-1,3)))
    print(k,out[k])
p="Tail03Curve"
out["curve"]={}
for k in ("Back","Tail42","Tail50","Tail58","BackMip0","BackMip3","BackMip4","Restored"):
    img=rgb(p,k)
    out["curve"][k]=dict(tail=measure(img[mask]),belt=measure(img[337:355,628:682].reshape(-1,3)),pants=measure(img[643:690,580:622].reshape(-1,3)))
    print(k,out["curve"][k])
(root/"zone03.json").write_text(json.dumps(out,indent=2)+"\n")
