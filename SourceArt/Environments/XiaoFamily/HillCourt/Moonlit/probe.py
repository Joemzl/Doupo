"""Prepare a test-only camera in /Game/Probe, never in Moonlit."""
import unreal as u
from pathlib import Path
studio=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert studio==Path(__file__).resolve().parents[5]/'Saved'/'Studio'
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
A=u.EditorAssetLibrary
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assert level.new_level('/Game/Probe',False)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
cam=actors.spawn_actor_from_class(u.CameraActor,u.Vector(316.926,-17.398,179.117),u.Rotator(0,-11,-149.29568))
cam.camera_component.set_field_of_view(68)
cam.set_editor_property('auto_activate_for_player',u.AutoReceiveInput.PLAYER0)
target=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,-200,0))
target.set_actor_rotation(u.Rotator(0,0,90),True)
rig='/Game/Doupo/Characters/XiaoYan/Teen/QingYi/'
hero=actors.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(0,-102,0),u.Rotator(0,0,-90))
body=hero.skeletal_mesh_component
body.set_skeletal_mesh_asset(A.load_asset(rig+'SK_XiaoYan_Teen_QingYi'))
body.override_animation_data(A.load_asset(rig+'A_QY_Punch1'),False,False,.22,0.)
target.static_mesh_component.set_static_mesh(A.load_asset(dst+'/SM_TrainingTarget'))
target.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
assert cam.get_path_name().startswith('/Game/Probe.')
stream=u.EditorLevelUtils.add_level_to_world(world,dst+'/L_Moonlit',u.LevelStreamingAlwaysLoaded)
assert stream
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Probe')
assert b'L_Moonlit' in (studio/'Content/Probe.umap').read_bytes()
