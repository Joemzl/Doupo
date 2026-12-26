"""Read every portable export in a clean Blender session. Temporary staging only."""
import bpy as b,json
from pathlib import Path
studio=Path(__file__).resolve().parents[5]/'Saved'/'Studio'
src=studio/'Input'
b.ops.wm.read_factory_settings(use_empty=True)
report={}
for name,info in json.loads((src/'meshes.json').read_text()).items():
    b.ops.object.select_all(action='DESELECT')
    b.ops.import_scene.gltf(filepath=str(src/(name+'.glb')))
    obj=next(o for o in b.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    pts=[obj.matrix_world@v.co for v in mesh.vertices]
    bounds=[list(map(f,zip(*[(p.x,-p.y,p.z) for p in pts]))) for f in (min,max)]
    assert all(abs(x-y)<.001 for row1,row2 in zip(bounds,info['bounds']) for x,y in zip(row1,row2))
    assert len(mesh.uv_layers)>0 and len(mesh.color_attributes)>0
    assert len(mesh.polygons)==info['triangles']
    report[name]=dict(bounds=bounds,tri=len(mesh.polygons),uv=mesh.uv_layers[0].name,color=mesh.color_attributes[0].name)
    if name=='SM_TrainingTarget':obj.location.y=2
(studio/'blender.json').write_text(json.dumps(report,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(studio/'Inspection.blend'))

