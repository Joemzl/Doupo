"""Executed by skin.py in a scratch UE 5.8 project. No asset saves."""
from pathlib import Path

import unreal as ue


folder = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
fbx = folder / "Skin.fbx"
if not (folder / "TestRig.uproject").is_file() or not fbx.is_file():
    raise RuntimeError("Run via skin.py --ue")

ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
tools = ue.AssetToolsHelpers.get_asset_tools()
options = ue.FbxImportUI()
options.set_editor_property("automated_import_should_detect_type", False)
options.set_editor_property("mesh_type_to_import", ue.FBXImportType.FBXIT_SKELETAL_MESH)
options.import_mesh = options.import_as_skeletal = options.create_physics_asset = True
options.import_materials = options.import_textures = options.import_animations = False
task = ue.AssetImportTask()
task.filename = str(fbx)
task.automated = True
task.save = False
task.destination_path = "/Game/TA08"
task.options = options
task.factory = ue.FbxFactory()
tools.import_asset_tasks([task])
mesh, = [o for o in task.get_objects() if isinstance(o, ue.SkeletalMesh)]
comp = ue.SkeletalMeshComponent()
comp.set_skeletal_mesh_asset(mesh)
if (comp.get_num_bones() != 24 or str(comp.get_bone_name(0)) != "root"
        or not mesh.get_editor_property("physics_asset") or not mesh.get_editor_property("skeleton")):
    raise RuntimeError("Unexpected skeletal mesh, skeleton or physics asset")

asset = tools.create_asset("IK_Check", task.destination_path, ue.IKRigDefinition, ue.IKRigDefinitionFactory())
ik = ue.IKRigController.get_controller(asset)
ik.set_skeletal_mesh(mesh)
ik.set_retarget_root("spine")
for chain, start, end in (("ArmL", "upper_arm_L", "hand_L"), ("ArmR", "upper_arm_R", "hand_R"),
                          ("LegL", "thigh_L", "foot_L"), ("LegR", "thigh_R", "foot_R"),
                          ("Spine", "spine_001", "spine_003")):
    if comp.get_bone_index(start) < 0 or not comp.bone_is_child_of(end, start):
        raise RuntimeError("Invalid chain " + chain)
    ik.add_retarget_chain(chain, start, end, "")
if len(ik.get_retarget_chains()) != 5 or str(ik.get_retarget_root()) != "spine":
    raise RuntimeError("Bad retarget setup")

root = ik.get_ref_pose_transform_of_bone("root")
scale = root.scale3d
if max(abs(s - 1) for s in (scale.x, scale.y, scale.z)) > .001 or abs(root.rotation.w) < .999:
    raise RuntimeError("Unexpected root transform " + str(root))
for side in ("L", "R"):
    toe = ik.get_ref_pose_transform_of_bone("toe_" + side).translation
    foot = ik.get_ref_pose_transform_of_bone("foot_" + side).translation
    if toe.x <= foot.x:
        raise RuntimeError("Foot must face +X")
box = mesh.get_imported_bounds()
height = box.box_extent.z * 2
expected = float((folder / "height.txt").read_text(encoding="ascii"))
if abs(height - expected) > .1:
    raise RuntimeError(f"UE height {height} cm, expected {expected} cm")
ue.log(f"TA08_UE_PASS height={height:.3f}cm base={box.origin.z-box.box_extent.z:.3f}cm "
       "root=unit forward=+X bones=24 chains=5 physics=yes")
