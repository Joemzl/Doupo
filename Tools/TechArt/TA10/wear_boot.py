"""Boot04 validation on the real B03f rig in an unsaved local scene."""
from pathlib import Path
from hashlib import sha256
import runpy,bpy,shutil,json,numpy as np
from mathutils.bvhtree import BVHTree
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="boots")
assert p["revision"]()=="f"
p["hem_release"]()
d,w,obj=p["data"],p["work"],p["obj"]
src=p["state"]["source"]
tmp=w/"Boot04"
for file,h in (("Assembly/Boot04/Boot04.blend","764a6d94532453fbb7f557ea0110247f79b13e22256cd70f1a6a823177e51d9e"),
               ("Assembly/Boot04/BootMap.npz","6ef99493d276251de930157512cfc0e64b0af32445ecac7d908d5eb4f7c7f0e3"),
               ("Assembly/PreflightB/budget.csv","d24117509762b96ebb3ff5d671e0c365c02478bdfec94d102de984b9e008ae8e"),
               ("body_boot.py","edcffd89ceaa5a338f44123bd66ac528270a7e58a6145f48431d0c21e066b6b5")):
    out=tmp/file
    out.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src/file,out)
    assert sha256(out.read_bytes()).hexdigest()==h
mod=runpy.run_path(str(tmp/"body_boot.py"))
names=mod["pieces"]
arr=p["arr"]
def weights(o):
    return [sorted((o.vertex_groups[g.group].name,g.weight) for g in v.groups) for v in o.data.vertices]
def faces(o):return np.array([f.vertices[:] for f in o.data.polygons])
def edges(f):
    e=np.sort(np.stack((f,np.roll(f,1,1)),axis=2).reshape(-1,2),axis=1)
    a,b=np.unique(e,axis=0,return_counts=True)
    return a[b!=2]
old={}
for n in names:
    a=obj[n].copy()
    a.data=obj[n].data.copy()
    bpy.context.collection.objects.link(a)
    old[n]=a
report,mapping=mod["apply"](obj,tmp)
boot=tmp/"Assembly/Boot04"
ref=np.load(boot/"BootMap.npz")
assert set(mapping)==set(ref.files) and all(np.array_equal(mapping[k],ref[k]) for k in mapping)
with bpy.data.libraries.load(str(boot/"Boot04.blend")) as (lib,dst):
    assert not lib.armatures and not lib.actions and sorted(lib.objects)==sorted(names)
    dst.objects=list(names)
sheets=dict(zip(names,dst.objects))
indices={}
directions=np.array([[x,y,z] for x in range(-1,2) for y in range(-1,2) for z in range(-1,2) if x or y or z],float)
directions/=np.linalg.norm(directions,axis=1)[:,None]
for n in names:
    a,b,c=old[n],obj[n],sheets[n]
    keep=mapping[n+"_vertex_to_old"]
    u=arr(a.data.vertices,"co",3)
    v=arr(b.data.vertices,"co",3)
    assert np.array_equal(u[keep],v) and np.array_equal(v,arr(c.data.vertices,"co",3))
    assert np.array_equal(faces(b),faces(c))
    wt=weights(a)
    assert [wt[i] for i in keep]==weights(b)==weights(c)
    assert np.array_equal(edges(faces(a)),edges(keep[faces(b)]))
    low=np.flatnonzero(u[:,2]<=.038)
    assert not np.setdiff1d(low,keep).size
    ids=np.flatnonzero(np.isin(keep,low))
    ball=ids[v[ids,1]<=np.median(v[ids,1])] if len(ids) else ids
    indices[n]=(keep,ids,ball)
    report[n].update(sole=len(ids),front=len(ball),boundary=len(edges(faces(a))))
meshes=[o.data for o in bpy.context.scene.objects if o.type=="MESH" and o not in old.values()]
totals=[sum(len(m.vertices) for m in meshes),sum(len(m.loops)-2*len(m.polygons) for m in meshes)]
print("merged inputs",totals,flush=True)
assert totals==[155148,300426]
for sub in ("Circle","Pass","Hem12"):
    inp=json.loads((w/sub/"c3poses.json").read_bytes())
    for label in inp:
        if sub!="Hem12":d["tracks"][label[5:]]=(.5 if label.endswith("066") else .4,None)
    d["readback"](inp)
d["readback"]({"A_QY_RunStart":json.loads((w/"Arm18/c3poses.json").read_bytes())["A_QY_RunStart"]})
clips=["RunStart","Run","RunStop","PassSideL","PassSideR","CircleL066","CircleR066","CircleL108","CircleR108"]
results={}
for clip in clips:
    count=round(d["tracks"][clip][0]*120)+1
    stats=dict(samples=count,max_kept_mm=0.,silhouette_mm=0.,floor_mm=9999.,lowest_forefoot_mm=9999.,feet_change_mm=0.,boot_cross=0,forefoot_within_2mm=dict(L=0,R=0))
    for i in range(count):
        pose=d["at"](clip,i/120)
        for name,(q,t) in pose.items():
            bone=p["bones"][name]
            bone.rotation_quaternion=q
            bone.location=t
        bpy.context.view_layer.update()
        dep=bpy.context.evaluated_depsgraph_get()
        for n in names:
            keep,ids,ball=indices[n]
            get=lambda o:arr(o.evaluated_get(dep).data.vertices,"co",3).astype(float)*1000
            before,after=get(old[n]),get(obj[n])
            delta=np.linalg.norm(before[keep]-after,axis=1)
            stats["max_kept_mm"]=max(stats["max_kept_mm"],float(delta.max()))
            span=np.max((before@directions.T).max(0)-(after@directions.T).max(0))
            stats["silhouette_mm"]=max(stats["silhouette_mm"],float(span))
            if len(ids):
                z=after[:,2].min()
                stats["forefoot_within_2mm"][n[-1]]+=int(abs(float(after[ball,2].min()))<=2.)
                stats["floor_mm"]=min(stats["floor_mm"],float(z))
                stats["lowest_forefoot_mm"]=min(stats["lowest_forefoot_mm"],float(after[ball,2].min()))
                stats["feet_change_mm"]=max(stats["feet_change_mm"],float(abs(z-before[:,2].min())),float(delta[ids].max()))
        a,b=[BVHTree.FromObject(obj["QY_Boot_"+s],dep) for s in "LR"]
        stats["boot_cross"]=max(stats["boot_cross"],len(a.overlap(b)))
    print(clip,stats,flush=True)
    assert stats["max_kept_mm"]<.001 and stats["feet_change_mm"]<.001
    results[clip]=stats
(tmp/"audit.json").write_text(json.dumps(dict(pieces=report,totals=totals,tracks=results),indent=2)+"\n")
