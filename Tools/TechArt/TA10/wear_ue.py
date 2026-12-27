"""Isolated legacy FBX import, followed by cold readback. Keep the skeleton read-only."""
from pathlib import Path
from hashlib import sha256
import json,unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert root==Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear/QYTest"
import os
variant = os.getenv("TA10_SKIN","")
assert variant in ("","SkinB","SkinD","FaceP1")
name = "SK_QY_FitB03b" if variant=="FaceP1" else "SK_QY_FitB02" if variant=="SkinD" else "SK_QY_"+(variant or "FitB")
if variant=="FaceP1":
    import runpy
    rev=runpy.run_path(str(Path(__file__).with_name("wear_variant.py")))["revision"]()
    assert rev!="a"
    name,variant="SK_QY_FitB03"+rev,"FaceP1"+rev
bake=os.getenv("TA10_BAKE")=="1"
zone03=os.getenv("TA10_ZONE03")=="1"
if zone03:
    assert bake and os.getenv("TA10_BODY04")=="1" and name=="SK_QY_FitB03f"
    name,variant="SK_QY_Zone03Study","Zone03"
    if os.getenv("TA10_CHIN")=="1":name,variant="SK_QY_Zone03Jaw","Zone03Jaw"
elif bake:
    assert name=="SK_QY_FitB03f"
    name,variant="SK_QY_Zone02Study","Zone02"
if not zone03 and os.getenv("TA10_BODY04")=="1":
    assert name=="SK_QY_FitB03f"
    name,variant="SK_QY_Body04Study","Body04"
    if os.getenv("TA10_CHIN")=="1":name,variant="SK_QY_ChinStudy","ChinStudy"
atlas=os.getenv("TA10_ATLAS")=="1"
if atlas:
    assert variant=="Body04"
    name,variant="SK_QY_Atlas04UV","Atlas04"
    if os.getenv("TA10_UV05")=="1":name,variant="SK_QY_Atlas05UV","Atlas05"
    if os.getenv("TA10_SURFACE")=="1":
        assert variant=="Atlas05"
        name,variant="SK_QY_Surface05","Surface05"
        if os.getenv("TA10_BAKE05")=="1":name,variant="SK_QY_Bake05","Bake05"
ref = json.loads((root/((name if variant else "reference")+".json")).read_bytes())
pins = json.loads((root/"pins.json").read_bytes())
lib = u.EditorAssetLibrary
dst = "/Game/"+ref["destination"]+"/"
old = dst.replace("FitB_v01","FitA_v01").replace("FitB_v02","FitA_v01").replace("FitB_v03","FitA_v01")
file = root/"Content"/ref["destination"]/(name+".uasset")
sk = lib.load_asset(old+"SK_QY_FitA_Skeleton")
assert sk
cold = file.exists()
if not cold:
    assert sha256((root/(name+".fbx")).read_bytes()).hexdigest()==ref["fbx"]
    u.SystemLibrary.execute_console_command(None,"Interchange.FeatureFlags.Import.FBX 0")
    task = u.AssetImportTask()
    task.automated = True
    task.save = False
    task.filename = str(root/(name+".fbx"))
    task.destination_path = dst.rstrip("/")
    task.destination_name = name
    ui = u.FbxImportUI()
    ui.set_editor_property("automated_import_should_detect_type",False)
    ui.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH
    ui.import_as_skeletal = ui.import_mesh = True
    ui.import_animations = ui.import_materials = ui.import_textures = ui.create_physics_asset = False
    ui.skeleton = sk
    data = ui.get_editor_property("skeletal_mesh_import_data")
    data.set_editor_property("import_morph_targets",True)
    data.set_editor_property("vertex_color_import_option",u.VertexColorImportOption.REPLACE)
    data.set_editor_property("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS if bake or atlas else u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.options = ui
    task.factory = u.FbxFactory()
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh, = [o for o in task.get_objects() if isinstance(o,u.SkeletalMesh)]
else:
    mesh = lib.load_asset(dst+name)
assert mesh and mesh.get_editor_property("skeleton")==sk
comp = u.SkeletalMeshComponent()
comp.set_skeletal_mesh_asset(mesh)
bones = [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
assert bones==json.loads((Path(__file__).resolve().parents[3]/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/ue_short.json").read_bytes())["bones"]
mapping = {}
zones={}
if bake:
    zones,audit=runpy.run_path(str(Path(__file__).with_name("wear_maps.py")))["setup"](root,dst,cold or variant=="Zone03Jaw")
slots = list(mesh.materials)
for slot in slots:
    label = str(slot.get_editor_property("material_slot_name"))
    part = label.removeprefix("Slot_")
    if atlas:
        mapping[label]=None
        continue
    mat = zones.get(part) or lib.load_asset(old+"M_FitA_"+part)
    assert mat and (part in zones or part in ("Head","Cloth","Detail"))
    if cold:
        assert mat==slot.get_editor_property("material_interface")
    else:
        slot.set_editor_property("material_interface",mat)
    mapping[label] = mat.get_path_name()
assert len(slots)==len(mapping)==3+len(zones)
names = sorted(str(k) for k in mesh.get_all_morph_target_names())
assert names==sorted(ref["morphs"]),(names,ref["morphs"])
for key in names:
    for v in ((-1.,0.,1.,0.) if key.startswith("Look") else (0.,.5,1.,0.)):
        comp.set_morph_target(key,v)
        assert abs(comp.get_morph_target(key)-v)<1.e-6
if not cold:
    mesh.set_editor_property("materials",slots)
    assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
for f,h in pins.items():
    assert sha256((root/"Content"/f).read_bytes()).hexdigest()==h,f
info = dict(engine=u.SystemLibrary.get_engine_version(),bones=bones,morphs=names,materials=mapping,
            pins=len(pins),sha=sha256(file.read_bytes()).hexdigest(),fbx=ref["fbx"],skeleton=sk.get_path_name())
if atlas:
    ed=u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
    assert ed.get_num_sections(mesh,0)==3
    info["sections"]=3
if bake:info["maps"]=audit
if cold:
    assert info==json.loads((root/(variant+"first.json")).read_bytes())
(root/(variant+("cold.json" if cold else "first.json"))).write_text(json.dumps(info,indent=2))
u.log("WEAR PASS cold="+str(cold))
