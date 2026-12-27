"""UE 5.8 import in an isolated project. Keep the original alpha and both cells."""
from pathlib import Path
import unreal as ue

folder = '/Game/Doupo/UI/Training'
file = Path(__file__).resolve().parent / 'T_TrainingAbilities.png'
task = ue.AssetImportTask()
for key, value in dict(filename=str(file), destination_path=folder,
                       automated=True, replace_existing=True, save=True).items():
    task.set_editor_property(key, value)
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
atlas = ue.EditorAssetLibrary.load_asset(folder + '/' + file.stem)
assert isinstance(atlas, ue.Texture2D)
atlas.set_editor_property('srgb', True)
atlas.set_editor_property('lod_group', ue.TextureGroup.TEXTUREGROUP_UI)
atlas.set_editor_property('compression_settings', ue.TextureCompressionSettings.TC_EDITOR_ICON)
atlas.set_editor_property('power_of_two_mode', ue.TexturePowerOfTwoSetting.RESIZE_TO_SPECIFIC_RESOLUTION)
atlas.set_editor_property('resize_during_build_x', 512)
atlas.set_editor_property('resize_during_build_y', 256)
atlas.set_editor_property('mip_gen_settings', ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
atlas.set_editor_property('filter', ue.TextureFilter.TF_TRILINEAR)
atlas.set_editor_property('never_stream', True)
assert ue.EditorAssetLibrary.save_loaded_asset(atlas, only_if_is_dirty=False)
ue.log('M1 HUD atlas saved: ' + str(atlas))
