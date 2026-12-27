"""Link the original technical lineup and the client review to the released bytes."""
import json,subprocess
from pathlib import Path
from hashlib import sha256
import numpy as np
from PIL import Image
base=Path(__file__).resolve().parents[3]
lab=base/"Saved/TA10"
rig=base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
def read(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
historical=rig/"History/CL05"
p=historical/"Release.sha256"
assets={k:h for h,k in (row.split() for row in p.read_text().splitlines())}
assert len(assets)==74
lfs=subprocess.check_output(["git","lfs","ls-files","-l","--include=Content/Doupo/Characters/XiaoYan/Teen/QingYi/**","ad0e11c"],cwd=base,text=True)
assert {row[67:]:row[:64] for row in lfs.splitlines()}==assets
folder=lab/"Lineup05/Studio/CL05"
rec=read(folder/"capture.json")
assert rec["manifest"]==digest(p) and len(rec["packages"])==12
assert all(assets[k]==v for k,v in rec["packages"].items())
assert len(rec["shots"])==24
log=(lab/"BWear/Wear/Studio-CL05.log").read_text(errors="replace")
assert "LINEUP PASS CL05" in log and "Success - 0 error(s), 0 warning(s)" in log and "LogExit: Exiting." in log
for row in rec["shots"]:
    pic=folder/row["file"]
    assert digest(pic)==row["hash"]
    with Image.open(pic) as im:
        im.load()
        assert im.size==(1024,1024)
    for key in ("Blink","Fist_L","Fist_R"):
        assert f" {key}="+format(row["blink" if key=="Blink" else "grip"],".6f")+"/" in row["stats"]
    del row["stats"]
def rgb(tag):
    with Image.open(folder/(tag+".png")) as im:return np.asarray(im.convert("RGB"),int)
checks={}
for view in ("Front","P38","N38"):
    a=rgb("Head_"+view)
    checks[view]=[int((abs(rgb(state+"_"+view)-a).max(2)>15).sum()) for state in ("Half","Closed","Reopen")]
    m,f,r=checks[view]
    assert 0<m<f and r<50,checks
for state in ("Half","Fist"):
    checks[state]=int((np.abs(rgb("Grip_"+state)-rgb("Grip_Open")).max(2)>12).sum())
    assert checks[state]>20
print("Studio",checks)
bench=lab/"BWear/Wear/Bake05UE08"
summary=dict(release="bbbf1f0",receipt=digest(historical/"Release.json"),studio=rec,studio_changes=checks,
             client=read(lab/"Bake05A.json"),comparison=read(lab/"CL05P2/client.json"),
             veil=read(lab/"VeilD01.json"),source=read(lab/"BWear/Bake05/read.json"),
             scenes={name:read(bench/name/"check.json") for name in ("Auto","Full","Mip0","Mip3","Mip4","Raw","Both","Warm","MoonRef","MoonA","MoonB","MoonCold")})
print([(n,v["neck_dark"]) for n,v in summary["scenes"].items()])
(rig/"Bake05.json").write_bytes((json.dumps(summary,indent=2)+"\n").encode())
