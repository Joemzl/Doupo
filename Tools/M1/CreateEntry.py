"""Run only to create the initial empty persistent map, before setting it as default."""
import unreal

path = "/Game/Doupo/Maps/L_Training"
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(path):
    raise RuntimeError("Refusing to overwrite an existing map")
if not levels.new_level(path):
    raise RuntimeError("Cannot create training level")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
start = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 350, 90), unreal.Rotator(yaw=-90))
if not start or not levels.save_current_level():
    raise RuntimeError("Cannot save player start")
unreal.log("M1Entry created")
