"""Rebuild Body04 once from the same f trial, check the independently opened source."""
import bpy,numpy as np,runpy,shutil,json
from hashlib import sha256
from pathlib import Path
here=Path(__file__).resolve().parent
base=here.parents[2]
home=base/"Saved/TA10/Body04"
rigdir=base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10"
source=base.parent/"ART-29/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29"
def transfer():
    for f,h in (("Assembly/Body04/Body04.blend","17e1a36fb5314c9fff77035bc5afd2b71ecdde19e16d0af4663a37db2016efbf"),
                ("Assembly/Body04/Parts.json","911dc3f3fac1e05d8b1ba1ff839a150e266fcafcc6ab8be5016a67e3ca5b44b4"),
                ("Assembly/Body04/Seam04.npz","981a1013606384450e31b5161e3eaf0c0e44fb1feb88fcd27871ce78c96549bd"),
                ("body_seam.py","f0a83b3d192dfd92b30abfe586084b7a1d541d9617c3a7a37e0207232169a297"),
                ("face_wear.py","d8abd6157c0a8b6edf298a0cb31b1b7e8e4292aa8e104df4f8ff7a6eb64a60ac"),
                ("face_zone02.py","ef20e68834c5f64d41bc85cfc4eecb5de5ce56cb4a562d2e5d7513decf35a2c5")):
        copy=home/Path(f).name
        shutil.copyfile(source/f,copy)
        assert sha256(copy.read_bytes()).hexdigest()==h,f

def verify(chin=False,save=True):
    home.mkdir(exist_ok=True)
    transfer()
    spec=json.loads((home/"Parts.json").read_bytes())
    contract=json.loads((rigdir/"UE/Stage4.json").read_bytes())
    assert spec["keys"]==sorted(contract["morphs"])
    def arr(seq,k,n,dtype=np.float32):
        a=np.empty((len(seq),n),dtype)
        seq.foreach_get(k,a.ravel())
        return a
    def weight(o):
        return [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices]
    def sign(o):
        m=o.data
        z=arr(m.vertices,"co",3)
        rec=spec["parts"][o.name.split(".")[0]]
        assert sha256(z.tobytes()).hexdigest()==rec["point_sha256"],o.name
        assert sha256(arr(m.loops,"vertex_index",1,np.int32).tobytes()).hexdigest()==rec["loop_sha256"]
        if not m.shape_keys:return {}
        assert np.array_equal(z,arr(m.shape_keys.key_blocks[0].data,"co",3))
        return {k.name:sha256(arr(k.data,"co",3).tobytes()).hexdigest() for k in m.shape_keys.key_blocks}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(home/"Body04.blend")) as (src,lib):
        assert not src.actions and not src.armatures
        lib.collections=["ART29_Body04"]
    original=lib.collections[0].objects
    assert len(original)==63 and set(original.keys())==set(spec["parts"])
    assert all(not o.data.shape_keys or not any(k.value for k in o.data.shape_keys.key_blocks) for o in original)
    data={o.name.split(".")[0]:(sign(o),weight(o)) for o in original}
    print("COLD",len(data),flush=True)
    p=runpy.run_path(str(here/"wear_p1.py"),run_name="body")
    assert p["revision"]()=="f"
    p["hem_release"]()
    obj=p["obj"]
    obs=[obj[n] for n in data]
    boot=p["work"]/"Boot04"
    assert sha256((boot/"body_boot.py").read_bytes()).hexdigest()=="edcffd89ceaa5a338f44123bd66ac528270a7e58a6145f48431d0c21e066b6b5"
    _,maps=runpy.run_path(str(boot/"body_boot.py"))["apply"](obj,boot)
    expected=np.load(boot/"Assembly/Boot04/BootMap.npz")
    assert set(maps)==set(expected) and all(np.array_equal(v,expected[k]) for k,v in maps.items())
    flap=obj["QY_BackFlap"]
    prior=flap.data.copy()
    changes,dots=runpy.run_path(str(home/"body_seam.py"))["apply"](obj)
    expected=np.load(home/"Seam04.npz")
    assert set(changes)==set(expected) and all(np.array_equal(v,expected[k]) for k,v in changes.items())
    selected={n.image for key in ("QY_Head_H35","QY_Tunic") for n in obj[key].data.materials[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image and n.image.name.startswith("Color_")}
    assert len(selected)==2
    for im in bpy.data.images:
        if im.name.startswith("Color_") and im not in selected:im.name="Unused_"+im.name
    zone=runpy.run_path(str(home/"face_zone02.py"))
    prep,color=zone["callbacks"]()
    for o in obs:
        if chin and o.name=="QY_Head_H35":
            zone["base"]["prep"](o)
            m=o.data
            prev=zone["norm"](m)
            x,y,z=zone["coords"](m.vertices).T
            pick=(abs(x)<30)&(y<-45)&(z>1454)&(z<1499)
            zone["touch"](o,{})
            field=zone["norm"](m)
            sel=pick[zone["loops"](m)]
            a,b=prev[sel].astype(float),field[sel].astype(float)
            angle=np.degrees(np.arccos(np.clip((zone["unit"](a)*zone["unit"](b)).sum(1),-1,1)))
            field[sel]=prev[sel]
            m.normals_split_custom_set(field.tolist())
            m.update()
            stats=dict(vertices=int(pick.sum()),corners=int(sel.sum()),peak=float(angle.max()),p95=float(np.percentile(angle,95)),over5=int((angle>5).sum()))
            print("CHIN",stats,flush=True)
            (home/"chin.json").write_text(json.dumps(stats))
        else:
            prep(o)
        assert sign(o)==data[o.name][0],o.name
        assert weight(o)==data[o.name][1],o.name
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:k.value=0.
    rig=obj["Armature"]
    rig.animation_data_clear()
    from mathutils import Matrix
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    assert len(rig.data.bones)==22
    assert sum(len(o.data.vertices) for o in obs)==155148
    assert sum(len(o.data.loops)-2*len(o.data.polygons) for o in obs)==300426
    group=bpy.data.collections.new("TA10_Body04")
    for o in [rig,*obs]:
        o.animation_data_clear()
        if o.type=="MESH" and o.data.shape_keys:o.data.shape_keys.animation_data_clear()
        group.objects.link(o)
    if save and not chin:bpy.data.libraries.write(str(home/"Body04_bound.blend"),{group},fake_user=True,compress=True)
    report=dict(parts=len(obs),keys=spec["keys"],key_blocks=sum(len(x[0]) for x in data.values()),seam_min=min(dots.values()),vertices=len(changes["vertices"]),faces=len(changes["faces"]),peak_mm=float(np.linalg.norm(changes["delta_mm"],axis=1).max()))
    if save and not chin:(home/"source.json").write_text(json.dumps(report,indent=2))
    print("REBUILD",report,flush=True)
    p["zone_color"]=color
    return p,prior
if __name__=="__main__":verify()
