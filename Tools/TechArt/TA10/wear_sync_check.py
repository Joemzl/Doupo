"""Independent change-of-pose acceptance for lit and base captures."""
import json,hashlib,re
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear"
def image(d,key):
    with Image.open(root/d/(key+".png")) as im:return np.asarray(im.convert("RGB")).astype(int)
result={}
for d in ("BenchMipFullSync","Moon08ReferenceSync","Moon08BakedSync"):
    rows=json.loads((root/d/"face.json").read_bytes())
    for r in rows:
        assert r["readback"]==r["blink"]==float(re.search(r" Blink=([0-9.]+)/",r["stats"])[1])
        assert hashlib.sha256((root/d/(r["name"]+".png")).read_bytes()).hexdigest()==r["sha256"]
    trials={}
    for tag in (("Auto_","Mip0_","Mip2_","Mip3_","Mip4_") if d.startswith("Bench") else ("",)):
        for j in (0,1,2):
            for mode in ("lit","base"):
                key=tag+str(j)+"_"+mode
                q=[image(d,tag+n+str(j)+"_"+mode)[285:425,180:590] for n in ("Open","Half","Closed","Reopen")]
                def area(a,b):return int((np.abs(a-b).max(2)>15).sum())
                scores=[area(q[0],p) for p in q[1:]]
                trials[key]=scores
                if not (300<scores[0]<scores[1] and scores[2]<50):print("BAD",d,key,scores)
    result[d]=dict(verified=len(rows),eye_changes=trials)
def roi(d,n):
    return image(d,"Down2_"+n)[514:550,412:466]
for channel in ("lit","normal","base"):
    b=roi("Moon08BakedSync",channel)
    def compare(x):return round(float(abs(x-b).mean()),4)
    result[channel]={k:compare(roi("Moon08BakedSync",k+"_"+channel)) for k in ("NoAO","Flat","FlatNoAO","Restored")}
    result[channel]["Reference"]=compare(roi("Moon08ReferenceSync",channel))
    print(channel,result[channel])
for d,n in (("BenchMipFull","Auto_Closed0_lit"),("Moon08Reference","Half0_lit"),("Moon08Baked","Half0_lit")):
    r=next(r for r in json.loads((root/d/"face.json").read_bytes()) if r["name"]==n)
    result[d]=dict(name=n,weight=r["blink"],original=hashlib.sha256((root/d/(n+".png")).read_bytes()).hexdigest())
(root/"sync.json").write_text(json.dumps(result,indent=2))
assert all(300<a<b and c<50 for v in result.values() for a,b,c in v.get("eye_changes",{}).values())
