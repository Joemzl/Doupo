import unreal as u, json
from pathlib import Path
here=Path(__file__).resolve().parent
out=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
assert out.resolve()==here.parents[2]/'Handoff'/'ENV01'
t=u.AssetImportTask()
t.filename=str(here/'HillCourt.glb')
t.destination_path='/Game/Probe'
t.automated=True
t.save=True
t.replace_existing=True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
rows=[]
for path in u.EditorAssetLibrary.list_assets('/Game/Probe'):
    obj=u.EditorAssetLibrary.load_asset(path)
    row=dict(path=path,type=obj.get_class().get_name())
    if isinstance(obj,u.StaticMesh):
        box=obj.get_bounding_box()
        row.update(min_cm=box.min.to_tuple(),max_cm=box.max.to_tuple(),tri=obj.get_num_triangles(0),slots=[s.material_interface.get_name() if s.material_interface else None for s in obj.static_materials])
    rows.append(row)
(out/'ue.json').write_text(json.dumps(dict(engine=u.SystemLibrary.get_engine_version(),assets=rows),indent=2))
assert sum('tri' in r for r in rows)==5
