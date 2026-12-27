"""PM-28 publication, byte for byte. No UE resave, symlinks, or package substitutions."""
from pathlib import Path
from hashlib import sha256
import json,subprocess,sys
base=Path(__file__).resolve().parents[3]
dest=base/"Content/Doupo/Characters/XiaoYan/Teen/QingYi"
doc=base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
source=base/"Saved/TA10/CL05"
def digest(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
assert __debug__
signature="17f3ef32838ab6b6d13f26b0b8ad08ea820faf35e19e94be11a9a49b667862bb"
write=sys.argv[1:]==["--publish"]
assert write or not sys.argv[1:]
if write:
    # This legacy exporter only reconstructs the original CL05 rehearsal.
    if (doc/"Release.json").exists():
        assert not read(doc/"Release.json").get("variant"),"Use the signed CL05Nape package, not the older CL05 export"
    assert base.parent.name=="W" and base.name=="TA-10"
    assert subprocess.check_output(["git","branch","--show-current"],cwd=base,text=True).strip()=="tools/ch01-lv01-s03/ta-10-qingyi-rig"
    assert digest(source/"CL05.sha256")==signature
    assert digest(source/"CL05.json")=="899c41814d51c3ffd777d0a65758872bfaf2a5ffa4edc4a41cfdaf2926b61f15"
    r=read(source/"CL05.json")
    assert r==read(doc/"CL05.json") and r.pop("trial")=="CL05"
    r["stage"]="release"
    r["manifest_sha256"]=signature
    r["manifest"]="Release.sha256"
    assert digest(source/"QYTest/cold.json")==r["readback_sha"]
    cold=read(source/"QYTest/cold.json")
    assert cold["packages"]==read(source/"QYTest/import.json")["packages"]=={**r["packages"],**r["surface_packages"]}
    for k in ("bones","morphs","root","slots","external","engine"):assert cold[k]==r[k]
    for n,c in cold["clips"].items():assert c=={k:v for k,v in r["clips"][n].items() if k!="source"}
else:
    r=read(doc/"Release.json")
    if r.get("variant")=="CL05Nape":
        assert digest(doc/"Release.json")=="5853c827dc7e30c86894edc947b6ff288f54ff0b0a7011519393a8894e3d2a97"
        assert r["base_manifest_sha256"]==signature and r["nape"]=="2f80596"
        assert r["textures"]["T_QY_05_Portrait_BaseColor"]["sha"]=="1ff8d5be3efb0a0bc3dd2da7d38eab4b2f4040cc5c768e75daf204c988298f10"
        signature="9f9ef43ec41ad6a36c9fe824f52b22df9d6f357b35931ce1efff67c2b030d222"
assert r["schema"]=="TA10.1" and r["stage"]=="release" and r["engine"].startswith("5.8.4-")
assert r["manifest_sha256"]==signature and r["root"]=="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/"
assert r["package_count"]==r["dependency_checked"]==len(r["packages"])==65
assert len(r["bones"])==22 and len(r["morphs"])==39 and len(r["clips"])==63
assert r["all_package_count"]==r["all_dependency_checked"]==74 and len(r["surface_packages"])==9
assert r["keys"]==2393 and r["samples"]==3087
assert r["surface_packages"]["M_QY_05_Cloth"].startswith("ebc41b92")
paths={**r["package_paths"],**r["surface_paths"]}
hashes={**r["packages"],**r["surface_packages"]}
assert len(paths)==len(hashes)==74 and paths.keys()==hashes.keys()
raw="".join(f"{hashes[k]}  {paths[k]}\n" for k in sorted(hashes)).encode()
assert sha256(raw).hexdigest()==signature
for n,p in paths.items():
    assert (base/p).resolve()==dest/(n+".uasset") and (base/p).parent==dest
    if write:assert digest(source/"QYTest"/p)==hashes[n]
def emit(p,data):
    if p.exists():assert p.read_bytes()==data,p
    else:
        with p.open("xb") as f:f.write(data)
if write:
    dest.mkdir(parents=True,exist_ok=True)
    assert not {f.name for f in dest.iterdir()}-{n+".uasset" for n in paths}
    for p in paths.values():emit(base/p,(source/"QYTest"/p).read_bytes())
assert {p.name for p in dest.iterdir()}=={n+".uasset" for n in paths}
for n,p in paths.items():assert digest(base/p)==hashes[n],n
if write:
    emit(doc/"Release.sha256",raw)
    emit(doc/"Release.json",(json.dumps(r,indent=2)+"\n").encode())
assert (doc/"Release.sha256").read_bytes()==raw
assert read(doc/"Release.json")==r
print(len(paths),sum((base/p).stat().st_size for p in paths.values()),r["engine"],r["external"],signature)
