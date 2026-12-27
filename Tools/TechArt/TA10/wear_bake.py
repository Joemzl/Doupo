"""Read the packed local Bake02, transfer by triangle/corner into a new skinned trial."""
from pathlib import Path
from hashlib import sha256
import os,bpy,shutil,numpy as np,json
def prepare(study,folder,fallback):
    src=study["state"]["source"]/"Assembly"
    new=os.getenv("TA10_ZONE03")=="1"
    label="Bake03" if new else "Bake02"
    tmp=study["work"]/label
    tmp.mkdir(exist_ok=True)
    items=(("Bake03/LocalBake.blend","e229dda1c30f2aa29375730257479490482cb2b6d317cd21fb5679116b744240"),
           ("Bake03/Zone03.npz","f43a8478ddff3280c6baf1084436179cb36a8bccfd5684517c79a628a5eed80d")) if new else (("Bake02/LocalBake.blend","a910432d9e09ac98b7a413c761427a6d5fa296d170c59f6a995765725212921e"),
                    ("Zone02/Zone02.npz","ffec528f453fae7e3348114cc2aaef5555568cb7a9c6c3d001cbf4f6a8dae860"))
    for path,sha in items:
        local=tmp/Path(path).name
        shutil.copyfile(src/path,local)
        assert sha256(local.read_bytes()).hexdigest()==sha
    pack=np.load(tmp/Path(items[1][0]).name)
    data={}
    with bpy.data.libraries.load(str(tmp/"LocalBake.blend")) as (lib,dst):
        assert not lib.actions and not lib.armatures
        names=list(lib.objects)
        dst.objects=names[:]
    assert len(names)==(38 if new else 36)
    parts=dict(zip(names,dst.objects))
    for im in bpy.data.images:
        if im.name.startswith("Color_") and im.name.count("."):
            im.name="UnusedBake_"+im.name
        if not im.name.startswith(("Arms_","Portrait_")):continue
        payload=bytes(im.packed_file.data)
        assert im.name in [a+"_"+b+".png" for a in ("Portrait","Arms") for b in ("BaseColor","Normal","ORM")],im.name
        assert payload==(src/label/"Maps"/im.name).read_bytes()
        assert tuple(im.size)==(2048,2048)
        assert im.colorspace_settings.name==("sRGB" if "BaseColor" in im.name else "Non-Color")
        (tmp/(("T_QY_B03_" if new else "T_QY_")+im.name)).write_bytes(payload)
        data[im.name]=sha256(payload).hexdigest()
    assert len(data)==6
    counts=[0,0]
    slots={}
    verts=study["arr"]
    def prep(o):
        if o.name not in parts:return
        m=o.data
        s=parts[o.name].data
        assert len(m.vertices)==len(s.vertices)
        assert np.array_equal(verts(m.loops,"vertex_index",1,np.int32),verts(s.loops,"vertex_index",1,np.int32)),o.name
        a=verts(s.vertices,"co",3)
        b=verts(m.vertices,"co",3)
        assert np.max(abs(a-b))<(.03201 if o.name.startswith("QY_Cord_") else .02),o.name
        if new and o.name=="QY_Head_H35" and os.getenv("TA10_CHIN")=="1":
            # A/B only. Restore pre-Zone02 split normals inside the submental window.
            x,y,z=(a*1000).T
            ids=verts(m.loops,"vertex_index",1,np.int32).ravel()
            mask=((abs(x)<30)&(y<-45)&(z>1454)&(z<1499))[ids]
            field=verts(s.corner_normals,"vector",3)
            field[mask]=verts(m.corner_normals,"vector",3)[mask]
            s.normals_split_custom_set(field.tolist())
            s.update()
        if new:
            assert np.array_equal(a,b),o.name
            def blocks(mesh):return {k.name:verts(k.data,"co",3) for k in mesh.shape_keys.key_blocks} if mesh.shape_keys else {}
            l,r=blocks(m),blocks(s)
            assert l.keys()==r.keys() and all(np.array_equal(l[k],r[k]) for k in l),o.name
        # Keep Blender's packed custom normals intact. Re-encoding can zero a tangent on Tunic 6827.
        weights=[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices]
        old=m
        o.data=m=s.copy()
        o.vertex_groups.clear()
        for i,row in enumerate(weights):
            for group,w in row:
                g=o.vertex_groups.get(group) or o.vertex_groups.new(name=group)
                g.add([i],w,"REPLACE")
        if m.shape_keys:o.shape_key_clear()
        m.vertices.foreach_set("co",a.ravel())
        if old.shape_keys:
            for prior in old.shape_keys.key_blocks:
                k=o.shape_key_add(name=prior.name,from_mix=False)
                value=verts(prior.data,"co",3)+(a-b)
                if s.shape_keys and prior.name in s.shape_keys.key_blocks and prior.name.startswith(("Blink","Look")):
                    value=verts(s.shape_keys.key_blocks[prior.name].data,"co",3)
                k.data.foreach_set("co",value.ravel())
        original_slots=[f.material_index for f in old.polygons]
        m.materials.clear()
        for mat in old.materials:m.materials.append(mat)
        for f,slot in zip(m.polygons,original_slots):f.material_index=slot
        for k in ("FitColor","UEPreview"):
            if k in m.color_attributes:m.color_attributes.remove(m.color_attributes[k])
        if m.uv_layers.get("Zone02"):m.uv_layers.remove(m.uv_layers["Zone02"])
        m.update()
        if o.name+"_faces" in pack:
            ids=pack[o.name+"_faces"].astype(int)
            uv=verts(s.uv_layers["Zone02"].data,"uv",2).reshape(-1,3,2)[ids]
            assert np.array_equal(uv*2048,pack[o.name])
            name=s.materials[s.polygons[int(ids[0])].material_index].name
            idx=("Portrait_Zone02","Arms_Zone02").index(name)
            assert np.array_equal(ids,np.flatnonzero([s.materials[f.material_index].name==name for f in s.polygons]))
            counts[idx]+=len(ids)
            slots[o.name]=dict.fromkeys(ids.tolist(),3+idx)
            if not m.uv_layers:m.uv_layers.new(name="UVMap")
            layer=m.uv_layers[0]
            y=verts(layer.data,"uv",2).reshape(-1,3,2)
            y[ids]=uv
            layer.data.foreach_set("uv",y.astype(np.float32).ravel())
            m.uv_layers.active_index=0
            layer.active_render=True

        if o.name in slots:
            m.calc_tangents(uvmap=m.uv_layers[0].name)
            tangents=verts(m.loops,"tangent",3).reshape(-1,3,3)[ids]
            assert np.max(abs(np.linalg.norm(tangents,axis=2)-1))<.001,o.name
            s.calc_tangents(uvmap="Zone02")
            ref=verts(s.loops,"tangent",3).reshape(-1,3,3)[ids]
            drift=np.linalg.norm(tangents-ref,axis=2).max()
            print(o.name,"tangent",drift,flush=True)
            assert drift<.001,o.name
            s.free_tangents()
            m.free_tangents()
    def color(o,p,i,mat,attr):
        if o.name in parts:
            attr.data[i].color=parts[o.name].data.color_attributes["FitColor"].data[i].color
        else:fallback(o,p,i,mat,attr)
    def finish(mesh):
        assert counts==[38548,59337 if new else 48409],counts
        if new:
            assert len(slots)==16 and len(slots["QY_Tail_L"])==7945 and len(slots["QY_Belt"])==2983
        assert len(mesh.data.uv_layers)==1
        dst=mesh.data
        stats=np.bincount([p.material_index for p in dst.polygons])
        assert list(stats[3:])==counts,stats
        (tmp/"read.json").write_text(json.dumps(dict(parts=names,sha=data,triangles=stats.tolist()),indent=2))
    return prep,color,slots,finish
