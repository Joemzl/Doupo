"""Preflight 63 unique CL paths and bind them to the reviewed inputs and measured key counts."""
from pathlib import Path
from hashlib import sha256
import json
base=Path(__file__).resolve().parents[3]
work=base/"Saved/TA10"
ue=base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
out=work/"Body04"
def read(p):return json.loads(p.read_bytes())
spec=read(ue/"Stage4.json")
manifest=read(base.parent/"ANIM-03/SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/take.json")
root=work/"Assembly04/QYTest"
cold,raw=[read(root/n) for n in ("cold.json","import.json")]
assert cold["packages"]==raw["packages"]
assert cold["bones"]==spec["bones"] and cold["root"]==spec["root"]+"/"
assert set(cold["clips"])==set(spec["clips"]) and len(cold["clips"])==63
motion=read(out/"assembly_motion.json")
assert motion.keys()==cold["clips"].keys()
result={}
for n,c in cold["clips"].items():
    if n.startswith("A_QY_Arc"):keys=54 if "Arc3" in n else 38
    elif n.startswith("A_QY_Circle"):keys=31 if n.endswith("066") else 25
    elif n.startswith("A_QY_PassSide"):keys=25
    else:keys=manifest["clips"][n]["samples"]
    assert raw["clips"][n]["nodes"]==keys==c["nodes"]==c["sampled_keys"],n
    assert abs(c["ue_s"]-(keys-1)/60)<.00001 and len(motion[n])==c["read_times"]
    diffs=sum(a!=b for q in motion[n].values() for a,b in q.values())
    assert diffs==0,n
    result[n]=dict(**c,source=spec["clips"][n],events=sorted(set().union(*(q.keys() for q in motion[n].values()))))
mesh=read(work/"BWear/Wear/QYTest/Body04cold.json")
assert mesh["bones"]==spec["bones"] and sorted(mesh["morphs"])==sorted(spec["morphs"])
assert set(mesh["materials"])==set(spec["slots"])
def digest(p):return sha256(p.read_bytes()).hexdigest()
assert cold["morphs"]==sorted(spec["morphs"]) and sorted(cold["slots"])==sorted(spec["slots"])
skin=spec["mesh"]
sk=skin+"_Skeleton"
assert cold["dependency_checked"]==65 and set(cold["packages"])=={sk,skin,*result}
paths={n:"Content/"+cold["root"][6:]+n+".uasset" for n in cold["packages"]}
assert all(digest(root/path)==cold["packages"][n] for n,path in paths.items())
assert digest(ue/"Hand02_closed.json")==spec["closed_hand"]
r=dict(cold,schema="TA10.1",stage="rehearsal",mesh=skin,skeleton=sk,package_paths=paths,
       cl_reference="21ba065",clips=result,source=read(out/"source.json"),hand=read(out/"hands.json"),
       shape="cb020d9",vertices=155148,triangles=300426,reference=spec["reference"],closed_hand=spec["closed_hand"],
       bound_sha=digest(out/"Body04_bound.blend"),fbx_sha=mesh["fbx"],sources=spec["sources"],
       package_count=len(paths),keys=sum(c["sampled_keys"] for c in result.values()),
       samples=sum(c["read_times"] for c in result.values()),motion_sha=digest(out/"assembly_motion.json"),
       readback_sha=digest(root/"cold.json"))
assert digest(root/(skin+".fbx"))==r["fbx_sha"]
(out/"proof.json").write_text(json.dumps(r,indent=2)+"\n")
print("Protocol",len(result),r["keys"],r["samples"],max((c["peak_cm"],n) for n,c in result.items()),max(c["root_cm"] for c in result.values()),max(c["root_deg"] for c in result.values()))
