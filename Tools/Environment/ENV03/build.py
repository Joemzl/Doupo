"""Run only in an empty disposable UE 5.8 project at Saved/ENV03/Stage."""
import unreal as u
import json
from pathlib import Path

root=Path(__file__).resolve().parents[3]
stage=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert stage.parent==root/'Saved/ENV03' and stage.name in ('Stage','StageB','Night','Night2','Night3','Pass4','Pass4B','Pass4C','Pass5','Pass5B','Pass5C','Pass6','Pass6B','Pass6C','Pass6D','Pass6E')
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE06'
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
manifest=json.loads((src/'manifest.json').read_text())['meshes']
editor=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
M=u.MaterialEditingLibrary
textures={'Stone':['Crags','Village','Crown','Hill'],'Summits':['Ridges'],'Bark':['Ancient'],'Loam':['Court','Apron'],'Cedar':['TrainingTarget'],'Sky':['Stars']}
emit={'Grove':.84,'Ridges':.69,'Crescent':5.6,'Windows':2.9,'Stars':1.}
def fetch(name,ext):
    if editor.does_asset_exist(dst+'/'+name):
        return editor.load_asset(dst+'/'+name)
    task=u.AssetImportTask()
    task.filename=str(src/(name+'.'+ext))
    task.destination_path=dst
    task.automated=True
    task.replace_existing=False
    task.save=False
    tools.import_asset_tasks([task])
    assert task.imported_object_paths,name
    obj=editor.load_asset(task.imported_object_paths[0])
    if ext=='glb' and obj.get_path_name().split('.')[0]!=dst+'/'+name:
        assert editor.rename_loaded_asset(obj,dst+'/'+name)
    if ext=='png':
        assert isinstance(obj,u.Texture2D)
        editor.save_loaded_asset(obj,False)
    return obj

def material(key):
    name='M_'+key
    path=dst+'/'+name
    if editor.does_asset_exist(path):
        return editor.load_asset(path)
    tex=next((tex for tex,groups in textures.items() if key in groups),None)
    texture=fetch('T_'+tex,'png') if tex else None
    mat=tools.create_asset(name,dst,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True)
    if key in emit:
        mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    def node(typ,x,y):
        return M.create_material_expression(mat,typ,x,y)
    value=node(u.MaterialExpressionVertexColor,-800,-120)
    if texture:
        sample=node(u.MaterialExpressionTextureSample,-800,130)
        sample.set_editor_property('texture',texture)
        mul=node(u.MaterialExpressionMultiply,-500,0)
        assert M.connect_material_expressions(value,'',mul,'A')
        assert M.connect_material_expressions(sample,'RGB',mul,'B')
        value=mul
    if key in emit:
        gain=node(u.MaterialExpressionMultiply,-230,0)
        gain.set_editor_property('const_b',emit[key])
        assert M.connect_material_expressions(value,'',gain,'A')
        assert M.connect_material_property(gain,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        assert M.connect_material_property(value,'',u.MaterialProperty.MP_BASE_COLOR)
        rough=node(u.MaterialExpressionConstant,-250,200)
        rough.set_editor_property('r',.83)
        assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
        ambient=node(u.MaterialExpressionMultiply,-250,430)
        ambient.set_editor_property('const_b',{'TrainingTarget':.37,'Crags':.29,'Ancient':.265,'Crown':.28,'Court':.186,'Apron':.186,'Verge':.23}.get(key,.152))
        assert M.connect_material_expressions(value,'',ambient,'A')
        assert M.connect_material_property(ambient,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    M.recompile_material(mat)
    assert editor.save_loaded_asset(mat,False)
    return mat

def spawn(klass,name,loc=(0,0,0),rotation=(0,0,0)):
    obj=actors.spawn_actor_from_class(klass,u.Vector(*loc),u.Rotator(*rotation))
    obj.set_actor_label(name)
    return obj

def build():
    assert not editor.does_asset_exist(dst+'/L_Moonlit'), 'Start from an empty Stage'
    assert levels.new_level(dst+'/L_Moonlit',False)
    for name in manifest:
        key=name[3:]
        mat=material(key)
        mesh=fetch(name,'glb')
        assert isinstance(mesh,u.StaticMesh)
        settings=mesh.get_editor_property('nanite_settings')
        settings.set_editor_property('enabled',False)
        mesh.set_editor_property('nanite_settings',settings)
        mesh.set_material(0,mat)
        body=mesh.get_editor_property('body_setup')
        body.set_editor_property('agg_geom',u.KAggregateGeom())
        body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        assert editor.save_loaded_asset(mesh,False)
        u.log('ENV03 IMPORT '+name+' '+str(mesh.get_num_triangles(0)))
        if key=='TrainingTarget':continue
        comp=spawn(u.StaticMeshActor,name).static_mesh_component
        comp.set_static_mesh(mesh)
        comp.set_collision_profile_name('NoCollision')
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        comp.set_cast_shadow(key in ('Crags','Crown','Ancient','Village'))
    for name,pitch,yaw,power,rgb in [
        ('Moon',-38,127,3.85,(.67,.8,1.)),
        ('SkyFill',-28,-58,2.24,(.64,.76,.93)),
        ('SleeveRim',-12,85,2.63,(.36,.65,1.))]:
        obj=spawn(u.DirectionalLight,name,(0,0,750),(0,pitch,yaw))
        l=obj.light_component
        l.set_mobility(u.ComponentMobility.MOVABLE)
        l.set_light_color(u.LinearColor(*rgb,1))
        l.set_intensity(power)
        l.set_cast_shadows(name=='Moon')
        l.set_editor_property('forward_shading_priority',int(name=='Moon'))
        l.set_editor_property('atmosphere_sun_light',False)
    pp=spawn(u.PostProcessVolume,'NightExposure')
    pp.set_editor_property('unbound',True)
    s=pp.get_editor_property('settings')
    for k,v in [('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL),
                ('auto_exposure_apply_physical_camera_exposure',False),
                ('auto_exposure_bias',0.),('bloom_intensity',.42),('vignette_intensity',.24),('motion_blur_amount',0.)]:
        s.set_editor_property('override_'+k,True)
        s.set_editor_property(k,v)
    pp.set_editor_property('settings',s)
    assert levels.save_current_level()
    u.log('ENV03 SAVED')
build()
