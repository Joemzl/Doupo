"""Freeze the reviewed inputs only. Never stage trial packages for game consumption."""
from pathlib import Path
import json,hashlib,sys
base=Path(__file__).resolve().parents[3]
qy=Path("SourceArt/Characters/XiaoYan/Teen/QingYi")
rig=base/qy/"Rig/TA10"
ue=rig/"UE"
anim=base.parent/"ANIM-03"/qy/"Animation/ANIM03"
asset="/Game/Doupo/Characters/XiaoYan/Teen/QingYi"
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def make():
    take=json.loads((anim/"take.json").read_bytes())
    clips={k:v["file"] for k,v in take["clips"].items()}
    assert len(clips)==30
    for stem in ("DodgeBack","DodgeBackSettle","Jump"):clips["A_QY_"+stem]="Arc/ReviewC3.blend"
    for side in "LR":
        clips["A_QY_PassSide"+side]="Arc/PassSide.blend"
        for r in ("066","108"):clips["A_QY_Circle"+side+r]="Arc/Circle.blend"
    clips["A_QY_RunStart"]="Arc/Swing.blend"
    for stem in ("Run","RunStop"):clips["A_QY_"+stem]="Arc/Hem04Twelve.blend"
    for punch in (1,2,3):
        for r in (66,79,82,92,95,105,106,107,108):
            clips[f"A_QY_Arc{punch}_{r:03}"]="Arc/Yield.blend" if r==66 else "Arc/Fixed.blend"
    assert len(clips)==63
    files=sorted(set(clips.values())|{"Arc/chain.json","Arc/yield.json","take.json"})
    sources={f:sha(anim/f) for f in files}
    for f,h in take["sha256"].items():
        if f in sources:assert sources[f]==h
    tool=Path(__file__).with_name("fit_c3.py").read_text(encoding="utf8")
    for f,h in sources.items():
        if f.startswith("Arc/") and f.endswith(".blend") and f!="Arc/Fixed.blend":
            assert h in tool,f
    hand=sha(ue/"Hand02_closed.json")
    assert hand=="58184bbb6109595eb696713d49ec08ce1617a9a07a8c39dee38d5bb6b8757213"
    approved=json.loads((ue/"Wear03f.json").read_bytes())["mesh"]
    return dict(stage="preflight",root=asset,mesh="SK_XiaoYan_Teen_QingYi",reference=sha(rig/"QY_01_TA10_v01.blend"),
                shape_reference=approved["sha"],bones=approved["bones"],morphs=approved["morphs"],
                slots=["Slot_Head","Slot_Cloth","Slot_Detail"],closed_hand=hand,sources=sources,clips=clips)
if __name__=="__main__":
    now=make()
    if "--candidate" in sys.argv:
        (base/"Saved/TA10/Stage4.json").write_text(json.dumps(now,indent=2)+"\n")
    else:
        expected=json.loads((ue/"Stage4.json").read_bytes())
        if now!=expected:raise RuntimeError("Inputs drifted. Review clip, chain, hand and mesh versions before import.")
    print(len(now["clips"]),"clips",len(now["sources"]),"sources",now["root"])
