"""TA10 UV04: cold comparison against the bound Body04, UV0 tangent and index replay."""
from pathlib import Path
from hashlib import sha256
import os,runpy
import bpy,numpy as np,json,shutil
base=Path(__file__).resolve().parents[3]
src=base.parent/"ART-29/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/UV04"
out=base/"Saved/TA10/UV04"
new=os.getenv("TA10_UV05")=="1"
rev="UV05" if new else "UV04"
atlas="Atlas05" if new else "Atlas04"
if new:
    src=src.with_name(rev)
    out=out.with_name(rev)
out.mkdir(exist_ok=True)
hashes={"UV04.blend":"1a9151bc85c62bc179cc7e51efab7a0988180492c8e5150cb2ebc7b2072c0238",
        "Layout.npz":"1cab33e4db8ce6a61a2421d8588db7afeae49138d02a1fc76032d83fcbdd9288",
        "Frames.npz":"a2c09e393926826c0f097f98870b198b94e574a58d16b966ea7dba6552a89800",
        "Slots.npz":"439dc6394c21bef8f4784e40cd9f041ba6759fda3ff01e1a90db6c24a388f542"}
if new:
    del hashes["UV04.blend"]
    hashes.update({"UV05.blend":"6526c24acc760069e44aeaa6e37ec09eb9f0c3d9e40e3770ac9087dca4897823",
                   "Layout.npz":"81b745dbe4b70b8336f8521be836e409131223e65c40496de0e5efd9e7e04009",
                   "Frames.npz":"cf87ca97638fb9fe2ab3c360dc574a33457da014b14f367cffd15f4dd8d235b2"})
for file,h in hashes.items():
    shutil.copyfile(src/file,out/file)
    assert sha256((out/file).read_bytes()).hexdigest()==h,file
layout,frames,slots=[np.load(out/(s+".npz")) for s in ("Layout","Frames","Slots")]
def read(file,label):
    with bpy.data.libraries.load(str(file)) as (lib,dst):
        assert not lib.actions
        dst.collections=[label]
    return {o.name.split(".")[0]:o for o in dst.collections[0].objects if o.type=="MESH"}
def arr(seq,key,size=3,dtype="f"):
    a=np.empty((len(seq),size),dtype)
    seq.foreach_get(key,a.ravel())
    return a
def keys(m):
    return {k.name:arr(k.data,"co") for k in m.shape_keys.key_blocks} if m.shape_keys else {}
bpy.ops.wm.read_factory_settings(use_empty=True)
obs=read(out/(rev+".blend"),"ART29_"+rev)
before=read(out.parent/"Body04/Body04_bound.blend","TA10_Body04")
assert len(obs)==63 and obs.keys()==before.keys()==set(slots.files)
total=np.zeros(3,dtype=int)
report={}
for name,o in sorted(obs.items()):
    m=o.data
    b=before[name].data
    v=arr(m.vertices,"co")
    assert np.array_equal(v,arr(b.vertices,"co"))
    assert np.array_equal(arr(m.loops,"vertex_index",1,"i"),arr(b.loops,"vertex_index",1,"i"))
    a,d=keys(m),keys(b)
    assert a.keys()==d.keys() and all(np.array_equal(a[k],d[k]) for k in a),name
    if b.uv_layers.active:assert np.array_equal(arr(b.uv_layers.active.data,"uv",2),arr(m.uv_layers[b.uv_layers.active.name].data,"uv",2))
    if new and name=="QY_Head_H35":
        # Replay the correction on a separate unmodified control, never on the release copy.
        control=read(out.parent/"Body04/Body04.blend","ART29_Body04")[name].data
        indices,exterior=runpy.run_path(str(Path(__file__).with_name("jaw03.py")))["patch"](control)
        diffs=np.linalg.norm(arr(m.corner_normals,"vector")-arr(control.corner_normals,"vector"),axis=1)
        assert len(indices)==3149 and diffs.max()<.001 and m.get("TA10_Jaw03")=="v1"
        jaw=dict(count=len(indices),outside=exterior,vs_control=float(diffs.max()))
        print("JAW",jaw)
    assert m.uv_layers.active.name==atlas
    for layer in list(m.uv_layers):
        if layer.name!=atlas:m.uv_layers.remove(layer)
    m.uv_layers[0].name="UVMap"
    m.uv_layers.active_index=0
    m.uv_layers[0].active_render=True
    m.update()
    uv=arr(m.uv_layers[0].data,"uv",2)
    assert np.array_equal(uv*2048,layout[name]) and uv.min()>=0 and uv.max()<=1,name
    m.calc_loop_triangles()
    ids=arr(m.loop_triangles,"polygon_index",1,"i").ravel()
    ix=arr(m.loop_triangles,"loops",3,"i")
    assert np.array_equal(ids,layout[name+"_faces"]) and np.array_equal(ix,layout[name+"_loops"]),name
    actual=np.array([0 if "5def688b" in mat.name else 1 if mat.name.startswith("tripo_") else 2 for mat in b.materials])[arr(b.polygons,"material_index",1,"i").ravel()]
    if name=="QY_Neck" or name.startswith(("LidLower_","LidUpper_","OrbitalWall_")):
        assert np.all(actual==2)
        actual[:]=0
    assert np.array_equal(actual,slots[name]),name
    c=np.bincount(actual[ids],minlength=3)
    total+=c
    m.calc_tangents(uvmap="UVMap")
    n=arr(m.corner_normals,"vector")
    t=arr(m.loops,"tangent")
    signs=arr(m.loops,"bitangent_sign",1).ravel()
    ref=frames[name+"_tangent"]
    def peak(x):return float(np.linalg.norm(x,axis=1).max())
    dn=peak(n-frames[name+"_normal"])
    dt=peak(t-ref[:,:3])
    assert np.array_equal(signs,ref[:,3]) and dt<.001 and dn<.001,name
    assert abs(np.linalg.norm(t,axis=1)-1).max()<.001 and abs((n*t).sum(1)).max()<.001,name
    m.free_tangents()
    report[name]=dict(slots=c.tolist(),corners=len(t),keys=len(a),dn=dn,dt=dt,
                      seams=len(frames[name+"_seam"]),sharp=len(frames[name+"_sharp"]))
summary={k:sum(x[k] for x in report.values()) for k in ("corners","keys","seams","sharp")}
summary.update(slots=total.tolist(),dn=max(x["dn"] for x in report.values()),dt=max(x["dt"] for x in report.values()))
assert total.tolist()==[94321,151607,54498] and summary["corners"]==898638
if new:summary["jaw"]=jaw
print(rev,"PASS",summary)
(out/"audit.json").write_text(json.dumps(dict(sha=hashes,summary=summary,parts=report),indent=2)+"\n")
