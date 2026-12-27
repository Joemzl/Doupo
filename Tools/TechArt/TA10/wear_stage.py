"""Prepare only a TA-10 throwaway UE project. Use the exact local packages, no redirectors."""
from pathlib import Path
from hashlib import sha256
import shutil,json,subprocess
base = Path(__file__).resolve().parents[3]
project = base/"Saved/TA10/BWear/Wear/QYTest"
assert base==Path.cwd() and base.name=="TA-10" and project.resolve()==project
src = base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
contents = project/"Content"
dest = "Doupo/Characters/XiaoYan/Teen/QingYi/Trials"
assert (project/"reference.json").is_file()
files = {}
def copy(p,q,h):
    assert q.resolve().is_relative_to(contents) and sha256(p.read_bytes()).hexdigest()==h
    q.parent.mkdir(exist_ok=True,parents=True)
    if not q.exists():
        shutil.copyfile(p,q)
    assert sha256(q.read_bytes()).hexdigest()==h
    files[q.relative_to(contents).as_posix()] = h
for title,ver in (("ue_short","A"),("ArcProof","A"),("C3","B"),("YieldProof","B")):
    data = json.loads((src/(title+".json")).read_bytes())
    for name,h in data["packages"].items():
        path = Path(dest)/("Fit"+ver+"_v01")/(name+".uasset")
        copy(src/"Content"/path,contents/path,h)
assert len(files)==85
env = base.parent/"ENV-03"
folder = "Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit"
rev = "5752e87"
def git(*args):
    return subprocess.check_output(["git","-C",str(env),*args]).decode().strip()
common = Path(git("rev-parse","--path-format=absolute","--git-common-dir"))
for row in git("ls-tree","-r",rev,"--",folder).splitlines():
    info,path = row.split("\t")
    oid = git("cat-file","blob",info.split()[-1]).split("oid sha256:")[1].split()[0]
    assert len(oid)==64 and all(c in "0123456789abcdef" for c in oid)
    copy(common/"lfs/objects"/oid[:2]/oid[2:4]/oid,project/path,oid)
assert len(files)==116
(project/"pins.json").write_text(json.dumps(files))
plugins = [dict(Name=k,Enabled=True) for k in ("PythonScriptPlugin","EditorScriptingUtilities")]
(project/"QYTest.uproject").write_text(json.dumps(dict(FileVersion=3,EngineAssociation="5.8",Plugins=plugins)))
(project/"Config").mkdir(exist_ok=True)
print("WEAR PROJECT",len(files))
