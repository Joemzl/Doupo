"""TA-10 private CL trial, cold package and timetable manifest. No file copies to live Content."""
from pathlib import Path
from hashlib import sha256
import json
base=Path(__file__).resolve().parents[3]
root=base/"Saved/TA10/CL05/QYTest"
ue=base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
def read(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
r=read(root/"cold.json")
hot=read(root/"import.json")
old=read(ue/"Body04.json")
surfaces=read(root/"SurfaceMaterials.json")
spec=read(ue/"Stage4.json")
assert r["packages"]==hot["packages"] and r["dependency_checked"]==len(r["packages"])==74
assert r["root"]==old["root"] and r["bones"]==old["bones"] and r["morphs"]==old["morphs"]
assert r["slots"]==spec["slots"]
assert set(r["packages"])=={old["mesh"],old["skeleton"],*old["clips"],*surfaces["packages"]}
assert all(r["packages"][k]==v for k,v in surfaces["packages"].items())
paths={n:"Content/"+r["root"][6:]+n+".uasset" for n in r["packages"]}
assert all(digest(root/path)==r["packages"][n] for n,path in paths.items())
assert r["clips"].keys()==old["clips"].keys() and len(r["clips"])==63
for n,c in r["clips"].items():
    for k in ("sampled_keys","ue_s","source_s","contact_s","read_times"):
        assert c[k]==old["clips"][n][k],(n,k)
    c["source"]=spec["clips"][n]
r.update(schema="TA10.1",stage="rehearsal",trial="CL05",mesh=old["mesh"],skeleton=old["skeleton"],
         shape="cb020d9",uv="b0921be",bake="f553785",slots=spec["slots"],closed_hand=old["closed_hand"],
         reference=old["reference"],package_paths=paths,package_count=len(paths),sources=spec["sources"],
         vertices=155148,triangles=300426,fbx_sha=digest(root/(old["mesh"]+".fbx")),
         materials=surfaces["materials"],textures=surfaces["textures"],
         keys=sum(c["sampled_keys"] for c in r["clips"].values()),
         samples=sum(c["read_times"] for c in r["clips"].values()),readback_sha=digest(root/"cold.json"))
assert not any("Trials/" in value or "Saved/" in value for value in paths.values())
print(r["package_count"],r["keys"],r["samples"],max((c["peak_cm"],k) for k,c in r["clips"].items()))
# Preserve the TA10.1 character scope. Materials are independently checked above.
r["all_package_count"]=len(paths)
r["all_dependency_checked"]=r["dependency_checked"]
r["surface_packages"]={k:r["packages"].pop(k) for k in surfaces["packages"]}
r["surface_paths"]={k:paths.pop(k) for k in surfaces["packages"]}
r["dependency_checked"]=r["package_count"]=len(paths)
assert len(paths)==65 and len(r["surface_paths"])==9
(root.parent/"CL05.json").write_bytes((json.dumps(r,indent=2)+"\n").encode())
def sign(folder):
    records={**r["packages"],**r["surface_packages"]}
    rel={**r["package_paths"],**r["surface_paths"]}
    data="".join(f"{records[k]}  {rel[k]}\n" for k in sorted(records))
    assert len(records)==74
    (folder/"CL05.sha256").write_bytes(data.encode())
    print("CL05.sha256",digest(folder/"CL05.sha256"),"CL05.json",digest(folder/"CL05.json"))
sign(root.parent)
