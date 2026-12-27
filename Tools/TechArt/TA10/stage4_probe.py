"""Private formal-directory rehearsal with a labelled fixture or locked Body04, never a release SK."""
from pathlib import Path
from hashlib import sha256
import json,runpy,os
tool=Path(__file__).resolve().parent
base=tool.parents[2]
assembly=os.getenv("TA10_ASSEMBLY")=="1"
cl05=os.getenv("TA10_CL05")=="1"
assert not cl05 or assembly
work=base/"Saved/TA10"/("CL05" if cl05 else "Assembly04" if assembly else "Stage4")/"QYTest"
assert Path(os.environ["TA10_STAGE"]).resolve()==work==work.resolve()
stage=runpy.run_path(str(tool/"stage4.py"))
target=json.loads((stage["ue"]/"Stage4.json").read_bytes())
assert len(target["clips"])==len(set(n.lower() for n in target["clips"]))==63
probe=target["mesh"] if assembly else "SK_QY_ProtocolProbe"
def assemble():
    import shutil
    src=base/"Saved/TA10/Stage4/QYTest"
    mesh=base/"Saved/TA10/BWear/Wear/QYTest/SK_QY_Body04Study.fbx"
    if cl05:mesh=mesh.with_name("SK_QY_Bake05.fbx")
    digest=sha256(mesh.read_bytes()).hexdigest()
    assert digest==("ed8f4ac8cd59f9fe68d84174eb23cb05fd7f6961a434470e2387aff956013413" if cl05 else "efe96ecb5741d4e9cd893c5a8d96497ffff6b555ad903deee0785980468b806a")
    info=json.loads((src/"reference.json").read_bytes())
    assert info["clips"].keys()==target["clips"].keys()
    del info["fbx"]["SK_QY_ProtocolProbe"]
    assert info["fbx"].keys()==info["clips"].keys()
    work.mkdir(parents=True,exist_ok=False)
    (work/"Content").mkdir()
    (work/"Config").mkdir()
    shutil.copyfile(src/"QYTest.uproject",work/"QYTest.uproject")
    for n,h in info["fbx"].items():
        assert sha256((src/(n+".fbx")).read_bytes()).hexdigest()==h
        shutil.copyfile(src/(n+".fbx"),work/(n+".fbx"))
    info["fbx"][probe]=digest
    shutil.copyfile(mesh,work/(probe+".fbx"))
    (work/"reference.json").write_text(json.dumps(info,allow_nan=False))
dest=target["root"]+"/"
def build():
    import bpy
    from mathutils import Matrix
    assert stage["make"]()==target and not work.exists()
    batch=runpy.run_path(str(tool/"batch.py"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps=60
    rig=runpy.run_path(str(tool/"trial.py"))["load_rig"]()
    assert set(rig.data.bones.keys())==set(target["bones"])
    turn=Matrix.Rotation(1.5707963267948966,4,"Z")@Matrix.Scale(100,4)
    rig.data.transform(turn)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.unit_settings.scale_length=.01
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new(probe)
    xyz=[]
    for bone in rig.data.bones:
        x,y,z=bone.head_local
        xyz.extend([(x,y,z),(x+1,y,z),(x,y,z+1)])
    mesh.from_pydata(xyz,[],[(i,i+1,i+2) for i in range(0,len(xyz),3)])
    uv=mesh.uv_layers.new()
    for i,c in enumerate(uv.data):c.uv=((0,0),(1,0),(0,1))[i%3]
    obj=bpy.data.objects.new(probe,mesh)
    bpy.context.collection.objects.link(obj)
    for j,bone in enumerate(rig.data.bones):
        obj.vertex_groups.new(name=bone.name).add([3*j,3*j+1,3*j+2],1.,"REPLACE")
    obj.modifiers.new("QY_01","ARMATURE").object=rig
    work.mkdir(parents=True)
    batch["save"](rig,probe,obj)
    rename=dict(RunStart="RunStartClear",Run="RunHem04",RunStop="RunStopHem04",Jump="StudyJump",DodgeBack="StudyBack",DodgeBackSettle="StudySettle")
    clips={}
    for file in sorted(set(target["clips"].values())):
        pairs={}
        for name,owner in target["clips"].items():
            if owner!=file:continue
            src="A_QY_"+rename.get(name[5:],name[5:])
            if file=="Arc/Yield.blend":src=src.replace("Arc","Yield")
            pairs[src]=name
        with bpy.data.libraries.load(str(stage["anim"]/file)) as (src,dst):
            assert set(pairs)<=set(src.actions),set(pairs)-set(src.actions)
            dst.actions=list(pairs)
        for act in dst.actions:
            label=pairs[act.name]
            act.name=label
            spec=batch["bake"](rig,act)
            if label.startswith("A_QY_Arc"):spec["contact"]=(.22,.20,.32)[int(label[8])-1]
            clips[label]=spec
        print(file,len(pairs),flush=True)
    assert set(clips)==set(target["clips"])
    (work/"Content").mkdir()
    (work/"Config").mkdir()
    (work/"QYTest.uproject").write_text(json.dumps(dict(FileVersion=3,EngineAssociation="5.8",Plugins=[dict(Name=n,Enabled=True) for n in ("PythonScriptPlugin","EditorScriptingUtilities")])))
    info=dict(take="C2",destination=target["root"][6:],clips=clips,fbx={n:sha256((work/(n+".fbx")).read_bytes()).hexdigest() for n in (probe,*clips)})
    (work/"reference.json").write_text(json.dumps(info,allow_nan=False))
    print("STAGE4 FBX",len(clips))
def engine():
    import unreal as u
    api=runpy.run_path(str(tool/"ue_read.py"),run_name="ta_c3")
    assert api["ROOT"]==work
    info=api["ref"]
    api["load_fbx"].__globals__["DEST"]=dest
    lib=u.EditorAssetLibrary
    cold=(work/"import.json").is_file()
    assert set(info["clips"])==set(target["clips"])
    for n,h in info["fbx"].items():assert api["file_hash"](work/(n+".fbx"))==h
    skin=lib.load_asset(dest+probe) if cold else api["load_fbx"](probe,tangents=cl05)
    sk=skin.get_editor_property("skeleton")
    assert sk and sk.get_path_name().startswith(dest)
    extras=set()
    if cl05:
        sm=runpy.run_path(str(tool/"surface05.py"))
        assert sm["folder"]==dest
        sm["setup"]()
        extra=json.loads((work/"SurfaceMaterials.json").read_bytes())
        extras=set(extra["packages"])
        assert len(extras)==9
        surfaces=list(skin.materials)
        assert [str(s.get_editor_property("material_slot_name")) for s in surfaces]==target["slots"]
        for slot,key in zip(surfaces,("Head","Cloth","Detail")):
            mat=lib.load_asset(dest+"M_QY_05_"+key)
            assert mat
            if cold:assert mat==slot.get_editor_property("material_interface")
            else:slot.set_editor_property("material_interface",mat)
        if not cold:skin.set_editor_property("materials",surfaces)
    if not cold:
        for item in (sk,skin):assert lib.save_loaded_asset(item,only_if_is_dirty=False)
    comp=u.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(skin)
    bones=[str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
    assert bones==target["bones"],bones
    if assembly:
        assert sk.get_path_name()==dest+probe+"_Skeleton."+probe+"_Skeleton"
        slots=[str(m.get_editor_property("material_slot_name")) for m in skin.materials]
        keys=sorted(str(k) for k in skin.get_all_morph_target_names())
        assert keys==sorted(target["morphs"]) and sorted(slots)==sorted(target["slots"]),(keys,slots)
    rows={}
    poses={}
    for n,spec in info["clips"].items():
        seq=lib.load_asset(dest+n) if cold else api["load_fbx"](n,sk)
        assert seq and seq.get_editor_property("skeleton")==sk
        assert seq.get_path_name()==dest+n+"."+n
        row=api["sample"](seq,spec,bones,u.AnimDataEvalType.COMPRESSED if cold else u.AnimDataEvalType.RAW,poses if cold else None)
        if not cold:assert lib.save_loaded_asset(seq,only_if_is_dirty=False)
        if assembly and cold:
            row["sampled_keys"]=u.AnimationLibrary.get_num_keys(seq)
            assert row["sampled_keys"]==row["nodes"],(n,row)
        rows[n]=row
    paths=list((work/"Content").rglob("*.uasset"))
    assert len(paths)==65+len(extras)
    packages={f.stem:api["file_hash"](f) for f in paths}
    assert set(packages)=={probe,probe+"_Skeleton",*rows,*extras}
    if cold:assert packages==json.loads((work/"import.json").read_bytes())["packages"]
    data=dict(engine=u.SystemLibrary.get_engine_version(),bones=bones,clips=rows,root=dest,packages=packages)
    if assembly:
        data.update(slots=slots,morphs=keys)
        if cold:
            registry=u.AssetRegistryHelpers.get_asset_registry()
            options=u.AssetRegistryDependencyOptions(include_soft_package_references=True,include_hard_package_references=True)
            allowed={dest+x for x in packages}
            acl={"/ACLPlugin/ACLAnimBoneCompressionSettings","/ACLPlugin/ACLAnimCurveCompressionSettings"}
            outside=set()
            for n in packages:
                deps={str(d) for d in registry.get_dependencies(dest+n,options)}
                assert all(d.startswith(("/Engine/","/Script/")) or d in allowed or d in acl for d in deps),(n,deps)
                if cl05 and n==probe:assert {dest+k for k in extra["materials"]}<=deps
                outside.update(deps-allowed)
                if n in rows or n==probe:assert dest+probe+"_Skeleton" in deps,(n,deps)
            data["external"]=sorted(outside)
            data["dependency_checked"]=len(packages)
    (work/("cold.json" if cold else "import.json")).write_text(json.dumps(data,indent=2)+"\n")
    if cold:(work/"poses.json").write_text(json.dumps(poses,allow_nan=False))
    u.log("STAGE4 PASS "+str(cold))
if __name__=="__main__":
    if os.getenv("TA10_STAGE_ENGINE")=="1":engine()
    elif assembly:assemble()
    else:build()
