"""Only read the approved LOD0 render section in a disposable project."""
from pathlib import Path
import unreal as u
import hashlib,json

root=Path(__file__).resolve().parents[3]
stage=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert stage.parent==root/'Saved/ENV03' and stage.name in ('Night4','Pass4','Pass5','Pass8B','Pass8C','Pass8D')
rel='Doupo/Environments/XiaoFamily/HillCourt/Moonlit/SM_TrainingTarget'
digest=hashlib.sha256((stage/'Content'/(rel+'.uasset')).read_bytes()).hexdigest()
assert digest=='12f3bddf4727c7d170ff870f76679044f795698f89cfb65a5eae78956733299e'
obj=u.EditorAssetLibrary.load_asset('/Game/'+rel)
assert obj.get_num_triangles(0)==5364 and obj.get_material(0).get_name()=='M_TrainingTarget'
vertices,indices,_,_,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(obj,0,0)
assert len(indices)==5364*3,len(indices)
report=dict(engine=u.SystemLibrary.get_engine_version(),asset_sha256=digest,section=0,lod=0,
            vertices_cm=[[p.x,p.y,p.z] for p in vertices],triangles=list(zip(*[iter(indices)]*3)))
(stage/'C3_target.json').write_text(json.dumps(report,separators=(',',':'))+'\n',encoding='utf8')
u.log('ENV03 TARGET READBACK '+str(len(vertices))+' vertices '+str(len(indices)//3)+' triangles')
