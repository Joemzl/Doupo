"""UE 5.8 Python commandlet. Run once for import and once in a fresh process for reload."""
from pathlib import Path
from hashlib import sha256
import json
import math
import os
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
WORK = Path(__file__).resolve().parents[3]/"Saved/TA10"
assert __debug__ and ROOT.name=="QYTest" and ROOT.is_relative_to(WORK)
assert ROOT==Path(os.environ.get("TA10_STAGE",WORK/"QYTest")).resolve()
assert (ROOT/"QYTest.uproject").exists() and "5.8." in u.SystemLibrary.get_engine_version()
ref = json.loads((ROOT/"reference.json").read_text(encoding="utf8"))
FIT = ref.get("destination")=="Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01"
DEST = "/Game/"+ref["destination"]+"/" if FIT else "/Game/TA10/"
SK = "SK_QY_FitA" if FIT else "SK_XiaoYan_Teen_QingYi"
lib = u.EditorAssetLibrary
ext = u.AnimPoseExtensions
world = u.AnimPoseSpaces.WORLD
u.SystemLibrary.execute_console_command(None,"Interchange.FeatureFlags.Import.FBX 0")


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def load_fbx(name, skeleton=None, *, tangents=False):
    # Legacy FBX is explicit. No automatic material, texture or physics imports.
    task = u.AssetImportTask()
    ui = u.FbxImportUI()
    clip = skeleton is not None
    ui.set_editor_property("automated_import_should_detect_type",False)
    ui.mesh_type_to_import = u.FBXImportType.FBXIT_ANIMATION if clip else u.FBXImportType.FBXIT_SKELETAL_MESH
    ui.import_as_skeletal = True
    ui.import_mesh = not clip
    ui.import_animations = clip
    ui.import_materials = ui.import_textures = ui.create_physics_asset = False
    if clip:
        ui.skeleton = skeleton
        data = ui.get_editor_property("anim_sequence_import_data")
        data.set_editor_property("use_default_sample_rate",False)
        data.set_editor_property("custom_sample_rate",60)
        data.set_editor_property("import_custom_attribute",False)
    else:
        data = ui.get_editor_property("skeletal_mesh_import_data")
        data.set_editor_property("import_morph_targets",True)
        data.set_editor_property("vertex_color_import_option",u.VertexColorImportOption.REPLACE)
        data.set_editor_property("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS if tangents else u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.automated = True
    task.save = False
    task.filename = str(ROOT/(name+".fbx"))
    task.destination_name = name
    task.destination_path = DEST.rstrip("/")
    task.options = ui
    task.factory = u.FbxFactory()
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset, = [o for o in task.get_objects() if isinstance(o,u.AnimSequence if clip else u.SkeletalMesh)]
    assert asset.get_name()==name,name
    return asset


def transform(tr):
    t,q,s = tr.translation,tr.rotation,tr.scale3d
    row = [t.x,t.y,t.z,q.w,q.x,q.y,q.z]
    assert all(math.isfinite(x) for x in row) and abs(math.hypot(*row[3:])-1)<1e-4
    scale = max(abs(x-1) for x in (s.x,s.y,s.z))
    assert scale<.001
    return row,scale


def times(name,spec):
    d,n = spec["seconds"],spec["steps"]
    extra = {spec["contact"],.30}
    if name.endswith("DodgeBackSettle"):
        extra.update(i/240-.28 for i in range(68,116))
    elif "Dodge" in name:
        extra.update(i/240 for i in range(68))
    if name.startswith("A_QY_Run") and ref["take"].startswith("C"):
        extra.update(i/120 for i in range(round(120*d)+1))
    if name.endswith("DodgeBack") and ref["take"].startswith("C"):
        extra.update((.260,.266667,.267,.270,.275,.279))
    if name.endswith("DodgeBackSettle") and ref["take"].startswith("C"):
        extra.update((.001,.003,.003333,.005,.01))
    if ref["take"].startswith("C2"):
        if name.endswith("DodgeBack"):
            extra.update((.033,.05,.054166667,.058333333,.133,.235))
        if name.endswith("Pull"):
            extra.update((.003333,.020,.045,.105,.12,.136667,.18))
    if name.endswith("Jump"):
        extra.update((.275,.5,.30,.42,.38,.28,.383125,.549,.483125))
    if name.endswith("Land"):
        extra.update((.001,.02,.052))
    if "Air" in name:
        extra.update((.199,.2,.201,.22,.27,.45,.495))
    return sorted({round(t,9) for t in [d*i/n for i in range(n+1)]+list(extra) if 0<=t<=d} | {round(d,9)})


def sample(seq,spec,bones,mode,save):
    d,n = spec["seconds"],spec["steps"]
    length = seq.get_play_length()
    assert not seq.get_editor_property("enable_root_motion") and abs(length-n/60)<1e-5
    assert len(spec["poses"])==n+1
    opts = u.AnimPoseEvaluationOptions()
    opts.set_editor_property("evaluation_type",mode)
    peak = root = rotation = scale = 0.
    frames = {}
    for t in times(seq.get_name(),spec):
        pose = ext.get_anim_pose_at_time(seq,min(t/d*length,length),opts)
        row = {}
        for k in bones:
            v,s = transform(ext.get_bone_pose(pose,k,world))
            row[k] = v
            scale = max(scale,s)
            if k=="root":
                root = max(root,math.hypot(*v[:3]))
                rotation = max(rotation,math.degrees(2*math.atan2(math.hypot(*v[4:]),abs(v[3]))))
                assert rotation<.01
        frames[t] = row
    for j,expected in enumerate(spec["poses"]):
        actual = frames[round(d*j/n,9)]
        peak = max(peak,max(math.dist(actual[k][:3],expected[k]) for k in bones))
    assert peak<.5 and root<.001,(seq.get_name(),peak,root)
    if save is not None:
        save[seq.get_name()] = frames
    return dict(nodes=n+1,read_times=len(frames),source_s=d,ue_s=length,contact_s=spec["contact"],
                peak_cm=peak,root_cm=root,root_deg=rotation,scale_error=scale)


def main():
    old = ref.get("existing",{})
    names = list(ref["clips"])
    assets = {SK,SK+"_Skeleton",*names}
    assert ref["take"] in ("A","B","C","C2")
    assert ("A_QY_DodgeBackSettle" in names)==(ref["take"]!="A")
    assert set(names)==set(ref["owners"]) and len(names)=={"A":23,"B":24,"C":30,"C2":72 if len(old)==52 else 45 if old else 30}[ref["take"]] and set(ref["fbx"])==assets-{SK+"_Skeleton"}
    assert all(n.startswith("A_QY_") and n[5:].replace("_","").isalnum() for n in names)
    for name,h in ref["fbx"].items():
        assert file_hash(ROOT/(name+".fbx"))==h,name
    if FIT:
        assets.update({"M_FitA_Head","M_FitA_Cloth","M_FitA_Detail","T_FitA_Head","T_FitA_Cloth"})
    folder = ROOT/"Content"/(ref["destination"] if FIT else "TA10")
    def hashes():
        return {p.stem:file_hash(p) for p in folder.glob("*.uasset")}
    before = hashes()
    reload = bool(before) and before!=old
    assert all(before.get(k)==h for k,h in old.items())
    assert before==old or set(before)==assets, "partial inventory"
    if reload:
        assert json.loads((ROOT/"import.json").read_text(encoding="utf8"))["packages"]==before
    mesh = lib.load_asset(DEST+SK) if before else load_fbx(SK)
    skel = mesh.get_editor_property("skeleton")
    assert skel.get_name()==SK+"_Skeleton"
    comp = u.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    bones = [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
    assert len(bones)==22 and bones[0]=="root" and set(bones)==set(ref["parents"])
    for k in bones[1:]:
        assert str(comp.get_parent_bone(k))==ref["parents"][k],k
    box = mesh.get_imported_bounds()
    height,base = box.box_extent.z*2,box.origin.z-box.box_extent.z
    morphs = sorted(str(k) for k in mesh.get_all_morph_target_names())
    assert abs(height-ref["height"])<.05 and abs(base)<.05
    assert morphs==sorted(ref["morphs"]),morphs
    if FIT:
        import runpy
        runpy.run_path(str(Path(__file__).with_name("fit_material.py")))["prepare"](mesh,ref,ROOT,DEST,bool(before))
    else:
        assert morphs==["Blink","Fist_L","Fist_R"] and len(mesh.materials)==1
    for k in morphs:
        for w in ((-1.,-.5,0,.5,1.,0.) if k.startswith("Look") else (0,.5,1.,0.)):
            comp.set_morph_target(k,w)
            assert abs(comp.get_morph_target(k)-w)<1e-5
    seqs = [lib.load_asset(DEST+n) if n in before else load_fbx(n,skel) for n in names]
    pose = ext.get_anim_pose_at_time(seqs[0],0.,u.AnimPoseEvaluationOptions())
    rest = {k:transform(ext.get_ref_bone_pose(pose,k,world))[0] for k in bones}
    err = max(math.dist(rest[k][:3],ref["rest"][k]) for k in bones)
    assert err<.05 and rest["hand_l"][1]<0<rest["hand_r"][1] and rest["ball_l"][0]>0,err
    result = dict(engine=u.SystemLibrary.get_engine_version(),height_cm=height,base_cm=base,
                  bones=bones,morphs=morphs,rest_cm=err,inputs=ref["inputs"],animations={})
    for label,mode in (("raw",u.AnimDataEvalType.RAW),("compressed",u.AnimDataEvalType.COMPRESSED)):
        if not reload and label=="compressed":
            continue
        poses = {"rest":rest}
        for seq in seqs:
            n = seq.get_name()
            assert seq.get_editor_property("skeleton")==skel
            row = sample(seq,ref["clips"][n],bones,mode,poses if reload else None)
            result["animations"].setdefault(n,{})[label] = row
            u.log(f"TA10 {label} {n} {row['peak_cm']:.5f} cm")
        if reload:
            (ROOT/(label+".json")).write_text(json.dumps(poses,allow_nan=False),encoding="utf8")
    if not reload:
        for item in [skel,mesh,*seqs]:
            if item.get_name() not in old:
                assert lib.save_loaded_asset(item,only_if_is_dirty=False)
    result["packages"] = hashes()
    assert set(result["packages"])==assets and (not reload or before==result["packages"])
    assert all(result["packages"][k]==v for k,v in old.items())
    stage = "reload" if reload else "import"
    (ROOT/(stage+".json")).write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf8")
    if (ROOT/"env_packages.json").exists():
        import runpy
        runpy.run_path(str(Path(__file__).with_name("fit_scene.py")))["check"](ROOT,mesh)
    u.log("TA10 "+stage.upper()+" PASS")


if ref["take"]=="HEAD":
    import runpy
    runpy.run_path(str(Path(__file__).with_name("head_ue.py")),init_globals=globals())
elif __name__!='ta_c3':
    main()
