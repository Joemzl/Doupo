"""Read back serialized assets in a fresh editor process, before shipping to the client."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[3]
stage=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert stage.parent==root/'Saved/ENV03' and stage.name in ('Stage','StageB','Night','Night2','Night3','Pass4','Pass4B','Pass4C','Pass5','Pass5B','Pass5C','Pass6','Pass6B','Pass6C','Pass6D','Pass6E')
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE06'
manifest=json.loads((src/'manifest.json').read_text())['meshes']
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
lib=u.EditorAssetLibrary
assert levels.load_level(dst+'/L_Moonlit')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
report=dict(version=u.SystemLibrary.get_engine_version(),world=world.get_path_name(),actors=[],lights={},meshes={})
for o in actors.get_all_level_actors():
    entry=dict(label=o.get_actor_label(),type=o.get_class().get_name())
    report['actors'].append(entry)
    if isinstance(o,u.StaticMeshActor):
        comp=o.static_mesh_component
        entry.update(mesh=comp.static_mesh.get_name(),collision=str(comp.get_collision_enabled()))
        assert comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        assert comp.static_mesh.get_name()==entry["label"]!='SM_TrainingTarget'
        assert comp.get_material(0)==comp.static_mesh.get_material(0)
    elif isinstance(o,u.DirectionalLight):
        report['lights'][entry['label']]=o.light_component.get_editor_property('forward_shading_priority')
    else:
        assert isinstance(o,u.PostProcessVolume),entry
assert report['lights']=={'Moon':1,'SleeveRim':0,'SkyFill':0}
assert sorted(i['mesh'] for i in report['actors'] if 'mesh' in i)==sorted(set(manifest)-{'SM_TrainingTarget'})
for name,info in manifest.items():
    mesh=lib.load_asset(dst+'/'+name)
    mat=mesh.get_material(0)
    assert mat.get_name()=='M_'+name[3:]
    body=mesh.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    assert sum(len(agg.get_editor_property(k)) for k in ['sphere_elems','box_elems','sphyl_elems','convex_elems'])==0
    assert body.get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX
    assert mesh.get_num_triangles(0)==info['triangles'],name
    b=mesh.get_bounding_box()
    bounds=[[round(v.x,3),round(v.y,3),round(v.z,3)] for v in (b.min,b.max)]
    u.log('ENV03 CHECK '+name+' '+str(bounds))
    for row,ref in zip(bounds,info['bounds']):
        assert all(abs(a-c*100)<.05 for a,c in zip(row,ref)),name
    report['meshes'][name]=dict(bounds_cm=bounds,tri=mesh.get_num_triangles(0),simple=0,
                               material=mat.get_name())
dummy=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,-200,0))
dummy.static_mesh_component.set_static_mesh(lib.load_asset(dst+'/SM_TrainingTarget'))
assert dummy.static_mesh_component.get_material(0).get_name()=='M_TrainingTarget'
for y in [-200,130,-200]:
    dummy.set_actor_location(u.Vector(0,y,0),False,True)
    origin,extent=dummy.get_actor_bounds(False)
    assert abs(origin.y-y)<.01 and abs(origin.z-80)<.01 and abs(extent.z-80)<.01
actors.destroy_actor(dummy)
report["target_y_sample_cm"]=[-200,130,-200]
(stage/'audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
u.log("ENV03 VERIFIED")
