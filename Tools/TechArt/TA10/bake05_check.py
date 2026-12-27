"""Reopen the released Bake05 and compare with UV05 before any UE import."""
from pathlib import Path
from hashlib import sha256
import bpy,numpy as np,runpy,json,shutil
tool=Path(__file__).resolve().parent
base=tool.parents[2]
src=base.parent/"ART-29/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake05"
out=base/"Saved/TA10/BWear/Bake05"
out.mkdir(exist_ok=True)
def digest(p):return sha256(p.read_bytes()).hexdigest()
assert digest(src/"maps.sha256")=="109682a6d49139100297092b66605065c7e08f815133d205aacda5337c0f7e2f"
want={"Bake05.blend","FitColor.npz"}|{"Maps/"+s+"_"+k+".png" for s in ("Portrait","Arms") for k in ("BaseColor","Normal","ORM")}
items={}
for line in (src/"maps.sha256").read_text().splitlines():
    h,n=line.split()
    if n not in want:continue
    dst=out/(("T_QY_05_"+Path(n).name) if n.startswith("Maps/") else n)
    shutil.copyfile(src/n,dst)
    assert digest(dst)==h,n
    items[n]=h
assert set(items)==want
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(out/"Bake05.blend")) as (lib,dst):
    assert not lib.actions and not lib.armatures
    dst.collections=["ART29_Bake05"]
obs=dst.collections[0].objects
colors=np.load(out/"FitColor.npz")
assert set(obs.keys())==set(colors.files) and len(obs)==63
uv=out.parents[1]/"UV05"
layout=np.load(uv/"Layout.npz")
frames=np.load(uv/"Frames.npz")
def arr(seq,key,d=3,dtype="f"):
    a=np.empty((len(seq),d),dtype)
    seq.foreach_get(key,a.ravel())
    return a
packed={sha256(bytes(im.packed_file.data)).hexdigest() for im in bpy.data.images if im.packed_file}
assert all(h in packed for n,h in items.items() if n.startswith("Maps/"))
with bpy.data.libraries.load(str(uv/"UV05.blend")) as (lib,dst):dst.collections=["ART29_UV05"]
ref={o.name.split(".")[0]:o.data for o in dst.collections[0].objects}
peak=0.
for o in obs:
    m=o.data
    n=o.name
    b=ref[n]
    assert np.array_equal(arr(m.vertices,"co"),arr(b.vertices,"co"))
    assert np.array_equal(arr(m.loops,"vertex_index",1,"i"),arr(b.loops,"vertex_index",1,"i"))
    assert bool(m.shape_keys)==bool(b.shape_keys)
    if b.shape_keys:
        assert m.shape_keys.key_blocks.keys()==b.shape_keys.key_blocks.keys()
        for k in b.shape_keys.key_blocks:assert np.array_equal(arr(k.data,"co"),arr(m.shape_keys.key_blocks[k.name].data,"co"))
    assert np.array_equal(arr(m.uv_layers["Atlas05"].data,"uv",2)*2048,layout[n])
    assert np.array_equal(arr(m.corner_normals,"vector"),frames[n+"_normal"])
    m.calc_tangents(uvmap="Atlas05")
    tangent=frames[n+"_tangent"]
    assert np.array_equal(arr(m.loops,"bitangent_sign",1).ravel(),tangent[:,3])
    peak=max(peak,float(np.linalg.norm(arr(m.loops,"tangent")-tangent[:,:3],axis=1).max()))
    assert peak<.001
    m.free_tangents()
    a=colors[n]
    col=arr(m.color_attributes["FitColor"].data,"color_srgb",4)
    assert a.dtype==np.uint8 and np.array_equal(np.rint(col*255).astype(np.uint8),a),n
print("BAKE05 PASS",len(obs),peak)
(out/"read.json").write_text(json.dumps(dict(sha=items,peak=peak),indent=2))
