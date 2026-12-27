"""Install the small editor-only capture module in the isolated lab, after cold import."""
from pathlib import Path
from hashlib import sha256
import json,shutil

base = Path(__file__).resolve().parents[3]
lab = base/"Saved/TA10/BWear"
proj = lab/"Wear/QYTest"
assert base.name=="TA-10" and base==Path.cwd() and proj.resolve()==proj
assert (proj/"cold.json").is_file()
src = Path(__file__).with_name("Preview")
for p in src.rglob("*"):
    if p.is_file():
        target = proj/("QYTest.uproject" if p.name=="Project.json" else p.relative_to(src))
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
shutil.copyfile(base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/QYFitB.h",proj/"Source/QYTest/QYFitB.h")
group = lab/"Arm18"
proof = json.loads((group/"c3.json").read_bytes())
for name,h in proof["packages"].items():
    rel = Path(proof["destination"])/(name+".uasset")
    assert sha256((group/rel).read_bytes()).hexdigest()==h
    shutil.copyfile(group/rel,proj/"Content"/rel)
