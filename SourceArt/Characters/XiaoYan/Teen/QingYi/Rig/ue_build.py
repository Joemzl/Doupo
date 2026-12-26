"""UE 5.8.4 headless import into a disposable QY project. Never run on Doupo."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert ROOT == Path(__file__).resolve().parents[6] / "Saved" / "TA09" and (ROOT/"QY.uproject").exists(), ROOT
ref = json.loads((ROOT/"reference.json").read_text(encoding="utf-8"))
DEST = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi"
SK = "SK_XiaoYan_Teen_QingYi"
MAT = "M_QY_Palette"
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")


def material():
    mat = tools.create_asset(MAT, DEST, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("use_material_attributes",False)
    mat.set_editor_property("used_with_skeletal_mesh",True)
    mat.set_editor_property("used_with_morph_targets",True)
    ed = u.MaterialEditingLibrary
    prop = u.MaterialProperty
    def expr(t, x, y):
        return ed.create_material_expression(mat,t,x,y)
    vertex = expr(u.MaterialExpressionVertexColor,-600,0)
    curve = expr(u.MaterialExpressionPower,-435,0)
    curve.set_editor_property("const_exponent",1.65)
    assert ed.connect_material_expressions(vertex,"",curve,"Base")
    light = expr(u.MaterialExpressionMultiply,-240,350)
    light.set_editor_property("const_b",.32)
    assert ed.connect_material_expressions(curve,"",light,"A")
    assert ed.connect_material_property(curve,"",prop.MP_BASE_COLOR)
    assert ed.connect_material_property(light,"",prop.MP_EMISSIVE_COLOR)
    for i,(target,value) in enumerate(((prop.MP_ROUGHNESS,.75),(prop.MP_SPECULAR,.18))):
        node=expr(u.MaterialExpressionConstant,-260,100+i*95)
        node.set_editor_property("r",value)
        assert ed.connect_material_property(node,"",target)
    ed.recompile_material(mat)
    return mat


def load_fbx(name, skeleton=None, reuse=None):
    task=u.AssetImportTask()
    ui=u.FbxImportUI()
    is_clip=skeleton is not None
    ui.set_editor_property("automated_import_should_detect_type", False)
    kinds=u.FBXImportType
    ui.set_editor_property("mesh_type_to_import", kinds.FBXIT_ANIMATION if is_clip else kinds.FBXIT_SKELETAL_MESH)
    ui.import_as_skeletal=True
    ui.import_mesh=not is_clip
    ui.import_animations=is_clip
    ui.import_materials=ui.import_textures=ui.create_physics_asset=False
    if is_clip:
        ui.skeleton=skeleton
        data=ui.get_editor_property("anim_sequence_import_data")
        data.set_editor_property("use_default_sample_rate",False)
        data.set_editor_property("custom_sample_rate",60)
        data.set_editor_property("import_custom_attribute",False)
    else:
        if reuse:
            ui.skeleton=reuse
        data=ui.get_editor_property("skeletal_mesh_import_data")
        data.set_editor_property("import_morph_targets",bool(ref.get("morphs")))
        data.set_editor_property("vertex_color_import_option",u.VertexColorImportOption.REPLACE)
        data.set_editor_property("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.automated=True
    task.save=False
    task.filename=str(ROOT/(name+".fbx"))
    task.destination_name=name
    task.destination_path=DEST
    task.options=ui
    task.factory=u.FbxFactory()
    tools.import_asset_tasks([task])
    result,=[o for o in task.get_objects() if isinstance(o,u.AnimSequence if is_clip else u.SkeletalMesh)]
    assert result.get_name()==name, result.get_name()
    return result


def inspect(mesh, skeleton, clips):
    comp=u.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    bones=[str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
    box=mesh.get_imported_bounds()
    h=2*box.box_extent.z
    base=box.origin.z-box.box_extent.z
    u.log(f"QY {h=:.3f} {base=:.3f} bones={len(bones)} materials={len(mesh.get_editor_property('materials'))}")
    assert len(bones)==22 and bones[0]=="root" and abs(h-ref["height"])<.05 and abs(base)<.05
    assert len(mesh.materials)==1 and mesh.get_editor_property('materials')[0].get_editor_property('material_interface').get_name()==MAT
    if ref.get("morphs"):
        targets = {str(n) for n in mesh.get_all_morph_target_names()}
        u.log("QY actual morph names "+str(targets))
        assert targets == set(ref["morphs"]), targets
        for key in ref["morphs"]:
            assert abs(comp.get_morph_target(key))<.0001, key
            for value in (0.,.5,1.,0.):
                comp.set_morph_target(key,value)
                assert abs(comp.get_morph_target(key)-value)<.0001
    report={k:v for k,v in ref.items() if k!="clips"}
    report.update(ue_height_cm=h,ue_base_cm=base,bones=bones,animations={})
    ext=u.AnimPoseExtensions
    options=u.AnimPoseEvaluationOptions()
    for anim in clips:
        name=anim.get_name()
        spec=ref["clips"][name]
        duration=anim.get_play_length()
        assert anim.get_editor_property("skeleton")==skeleton and not anim.get_editor_property("enable_root_motion")
        assert abs(duration-spec["steps"]/60)<.001, (name,duration)
        peak,root_shift,scale_error=0.,0.,0.
        for i,row in enumerate(spec["poses"]):
            pose=ext.get_anim_pose_at_time(anim,min(i/60,duration),options)
            for key in bones:
                tr=ext.get_bone_pose(pose,key,u.AnimPoseSpaces.WORLD)
                pos=tr.translation
                scale_error=max(scale_error,*(abs(s-1) for s in (tr.scale3d.x,tr.scale3d.y,tr.scale3d.z)))
                error=math.dist(row[key],(pos.x,pos.y,pos.z))
                if key=="root":
                    root_shift=max(root_shift,pos.length())
                    assert abs(tr.rotation.w)>.9999
                if error>peak:
                    peak=error
        u.log(f"QY {name} {duration=:.6f} {peak=:.5f}cm {scale_error=:.5f} {root_shift=:.5f}")
        report["animations"][name]=dict(frames=spec["steps"]+1,secs=duration,source=spec["seconds"],
            contact=spec["contact"],peak_cm=peak,scale_error=scale_error,root_cm=root_shift)
        assert peak<.5 and root_shift<.001 and scale_error<.001
    (ROOT/"verified.json").write_text(json.dumps(report,indent=2),encoding="utf-8")


if __name__ == 'qy_helpers':
    # travel_ue.py owns the operation and may only add animation sequences.
    assert ref.get('travel') is True
elif lib.does_asset_exist(DEST+"/"+SK):
    mesh=lib.load_asset(DEST+"/"+SK)
    skeleton=mesh.get_editor_property("skeleton")
    missing=[name for name in ref["clips"] if not lib.does_asset_exist(DEST+"/"+name)]
    if missing:
        assert not ref["probe"] and set(missing) in ({"A_QY_Dodge"},{"A_QY_Punch1","A_QY_Punch2","A_QY_Punch3"})
        for name in missing:
            assert lib.save_loaded_asset(load_fbx(name,skeleton),only_if_is_dirty=False)
        u.log("QY IMPORTED " + ", ".join(missing))
    clips=[lib.load_asset(DEST+"/"+name) for name in ref["clips"]]
    inspect(mesh,skeleton,clips)
    u.log("QY IMPORT CHECK PASS" if missing else "QY RELOAD PASS")
else:
    reuse=lib.load_asset(DEST+"/"+SK+"_Skeleton") if lib.does_asset_exist(DEST+"/"+SK+"_Skeleton") else None
    mat=lib.load_asset(DEST+"/"+MAT) if reuse else material()
    mesh=load_fbx(SK,reuse=reuse)
    slots=mesh.get_editor_property("materials")
    slots[0].set_editor_property("material_interface",mat)
    mesh.set_editor_property("materials",slots)
    skeleton=mesh.get_editor_property("skeleton")
    if reuse:
        assert skeleton==reuse and mat
    clips=[lib.load_asset(DEST+"/"+name) if reuse else load_fbx(name,skeleton) for name in ref["clips"]]
    inspect(mesh,skeleton,clips)
    for asset in ([] if ref["probe"] else (mesh,) if reuse else (mat,skeleton,mesh,*clips)):
        assert lib.save_loaded_asset(asset,only_if_is_dirty=False)
    u.log("QY IMPORT PASS")
