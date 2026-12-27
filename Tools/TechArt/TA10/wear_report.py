"""Collect FitB03f proof from a complete local run without moving any UE assets."""
from pathlib import Path
import json,hashlib
from PIL import Image
repo=Path(__file__).resolve().parents[3]
lab=repo/"Saved/TA10/BWear"
wear=lab/"Wear"
rig=repo/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
def read(name):
    return json.loads((lab/name).read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def images(folder,expected):
    files=sorted((wear/folder).glob("*.png"))
    files=[f for f in files if not f.name.startswith("Warm")]
    assert len(files)==expected
    digest=hashlib.sha256()
    for f in files:
        with Image.open(f) as im:
            im.load()
            digest.update(f.name.encode())
            digest.update(im.tobytes())
    return dict(count=len(files),pixels_sha256=digest.hexdigest())
def contacts(rows,field):
    out={}
    for label,frames in rows.items():
        summary={}
        out[label]=summary
        for idx,row in frames.items():
            pairs=row[field] if field else row
            for pair,r in pairs.items():
                if not r["segments"]:continue
                item=summary.setdefault(pair,dict(samples=0,peak=0,player=0))
                item["samples"]+=1
                item["peak"]=max(item["peak"],r["segments"])
                item["player"]+=int(r.get("player",0)>0)
    return out
mesh=read("Wear/QYTest/FaceP1fcold.json")
assert mesh==read("Wear/QYTest/FaceP1ffirst.json")
assert len(mesh["bones"])==22 and len(mesh["morphs"])==39 and len(mesh["materials"])==3
assert mesh["pins"]==116
assert mesh["sha"]==sha(rig/"Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v03/SK_QY_FitB03f.uasset")
circle=read("steppants05.json")
assert sum(r["samples"] for r in circle.values())==428
assert not any(r["outer"] or r["boot"] for r in circle.values())
hands=read("circle_hands05.json")
arms=read("pantsue05.json")["12"]
assert not hands and len(arms)==4 and not any(arms.values())
movies=read("Wear/Review03f/checked.json")
assert sum(r["frames"] for r in movies.values())==609
for k,r in movies.items():assert sha(wear/"Review03f"/(k+".mp4"))==r["mp4_sha256"]
adj=read("adjacent05.json")
assert [len(adj[k]) for k in ("Run","PassSideL","PassSideR")]==[65,48,48]
summary=contacts(adj,"")
for label in ("PassSideL","PassSideR"):
    for pair in ("QY_Tail_L/QY_Trouser_L","QY_Lining_L/QY_Trouser_L","QY_FrontFlap/QY_Trouser_L","QY_FrontFlap/QY_Trouser_R"):
        assert pair not in summary[label]
patch=read("probepants05.json")
mix=read("passblend05.json")
assert sum(r["samples"] for r in mix.values())==1056
assert not any(r["legs"] or r["boot"] for r in mix.values())
report=dict(mesh=mesh,hem05=sha(lab/"Front05.npz"),arms=arms,circleHands=hands,circle=circle,
            passSide=read("pass0305.json"),blend=mix,adjacent=summary,passB=contacts(read("PassView.json"),"hits"),
            passF=contacts(read("PassViewF.json"),"hits"),run39375=adj["Run"]["29"],run400=adj["Run"]["32"],
            back208=patch["69"],movies=movies,focus=images("Focus05",80),bench=images("BenchReference",54))
(lab/"Wear03f.json").write_text(json.dumps(report,indent=2)+"\n")
print(report["passB"],report["focus"],report["bench"])
