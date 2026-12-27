"""Run in a UE 5.8 editor commandlet. Only writes the dedicated hill court sound folder."""
from pathlib import Path
import unreal as ue


folder = '/Game/Doupo/Audio/HillCourt'
waves = Path(__file__).resolve().parents[3] / 'Saved/AudioLab/Waves'
library = ue.EditorAssetLibrary
tasks = []
for wave in sorted(waves.glob('SW_*.wav')):
    task = ue.AssetImportTask()
    for key, val in dict(filename=str(wave), automated=True, replace_existing=True,
                         destination_path=folder, save=True).items():
        task.set_editor_property(key, val)
    tasks.append(task)
assert len(tasks) == 13
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for task in tasks:
    name = Path(task.get_editor_property('filename')).stem
    clip = library.load_asset(folder + '/' + name)
    assert isinstance(clip, ue.SoundWave), name
    loop = name == 'SW_Moonlit'
    clip.set_editor_property('looping', loop)
    assert library.save_loaded_asset(clip, only_if_is_dirty=False)
    ue.log('M1Sound ' + name + ' loop=' + str(loop))
ue.log('M1Sound import completed')
