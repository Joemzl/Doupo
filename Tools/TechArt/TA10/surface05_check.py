"""Read independent rendered channels, shot metadata and turn cadence after UE exits."""
import json,sys
from pathlib import Path
from hashlib import sha256
from PIL import Image
import numpy as np
base=Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear"
def read(p):return json.loads(p.read_bytes())
def check(d,n,h,w):
    path=d/n
    assert sha256(path.read_bytes()).hexdigest()==h,path
    with Image.open(path) as im:
        im.load()
        assert im.size==w
def rgb(d,n):
    with Image.open(d/(n+".png")) as im:return np.asarray(im.convert("RGB")).astype(int)
for view in sys.argv[1:]:
    d=base/"Bake05UE08"/view
    portrait=read(d/"face.json")
    player=read(d/"player.json")
    assert len(set(r["name"] for r in portrait))==len(portrait)==71
    assert len({r["file"] for r in player})==len(player)==8
    for r in portrait:
        check(d,r["name"]+".png",r["sha256"],(768,768))
        assert r["review"]==view and r["readback"]==r["blink"] and r["subject"].endswith("/SK_QY_Bake05")
        assert len(set(r["materials"]))==3 and not any("DefaultMaterial" in n for n in r["materials"])
    for r in player:
        check(d,r["file"],r["sha256"],(1280,720))
        assert r["mode"]==view and "SK_QY_Bake05." in r["mesh"] and r["materials"]==portrait[0]["materials"]
        if r["file"]=="Base.png":
            assert abs(r["fov"]-83.9329)<.001 and abs(r["point"][1]-767.227)<.001
    eyes=[]
    for j in range(3):
        for channel in ("lit","base"):
            a,*b=[rgb(d,n+str(j)+"_"+channel)[285:425,180:590] for n in ("Open","Half","Closed","Reopen")]
            scores=[int((np.abs(x-a).max(2)>15).sum()) for x in b]
            eyes.append(scores)
            assert 300<scores[0]<scores[1] and scores[2]<50,(d,j,channel,scores)
    neck=rgb(d,"Down2_lit")
    mask=rgb(d,"Down2_base")
    pixels=neck[608:641,433:456]
    skin=mask[608:641,433:456,0]>170
    ref=rgb(base/"Moon08ReferenceSync","Down2_lit")
    stats=dict(review=view,face=len(portrait),player=len(player),eye_changes=eyes,
               chin=float(abs(neck-ref)[514:550,412:466].mean()),neck_dark=int(((pixels.mean(2)<55)&skin).sum()),
               tunic=neck[631,448].tolist(),neck=neck[621,438].tolist(),tunic_base=mask[631,448].tolist())
    if (d/"Turn").exists():
        turn=read(d/"Turn/samples.json")
        assert len(turn)==240
        for j,r in enumerate(turn):
            i=j%120
            assert r["index"]==i and r["yaw"]==-90+3*i and r["camera"]==("Player" if j<120 else "Belt")
            check(d/"Turn",r["file"],r["sha256"],(1280,720))
        assert len({r["sha256"] for r in turn})==240
        stats["turn"]=len(turn)
    print(stats)
    (d/"check.json").write_text(json.dumps(stats,indent=2)+"\n")
