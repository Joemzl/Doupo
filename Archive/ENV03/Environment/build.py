"""Run only in an empty disposable UE 5.8 project at Saved/ENV03/Stage."""
import unreal as u
import json
from pathlib import Path

root=Path(__file__).resolve().parents[3]
stage=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert stage.parent==root/'Saved/ENV03' and stage.name in ('Pass7','Pass7B','Pass7C','Pass7D')
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE07'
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
    def wire(src,dst,slot='',pin=''):
        assert M.connect_material_expressions(src,pin,dst,slot),str(dst)+slot
        return dst
    def pair(typ,a,b,x,y):
        out=node(typ,x,y)
        wire(a,out,'A')
        wire(b,out,'B')
        return out
    if key=='Crags':
        # Use the existing T_Stone for all three surfaces. A unit pixel normal
        # squared by component is a partition of unity, including under bevels.
        pos=node(u.MaterialExpressionWorldPosition,-1880,190)
        uv=node(u.MaterialExpressionMultiply,-1610,190)
        uv.set_editor_property('const_b',.0062)
        wire(pos,uv,'A')
        normal=node(u.MaterialExpressionPixelNormalWS,-1840,680)
        weight=pair(u.MaterialExpressionMultiply,normal,normal,-1580,680)
        def mask(expr,axes,x,y):
            tap=node(u.MaterialExpressionComponentMask,x,y)
            for channel in 'rgba':
                tap.set_editor_property(channel,channel in axes)
            return wire(expr,tap)
        terms=[]
        for index,(axes,component) in enumerate([('gb','r'),('rb','g'),('rg','b')]):
            row=180+index*370
            coords=mask(uv,axes,-1350,row)
            sample=node(u.MaterialExpressionTextureSample,-1110,row)
            sample.set_editor_property('texture',texture)
            wire(coords,sample,'UVs')
            factor=mask(weight,component,-1120,row+230)
            term=node(u.MaterialExpressionMultiply,-805,row)
            wire(sample,term,'A','RGB')
            wire(factor,term,'B')
            terms.append(term)
        blended=pair(u.MaterialExpressionAdd,terms[0],terms[1],-595,275)
        blended=pair(u.MaterialExpressionAdd,blended,terms[2],-417,544)
        value=pair(u.MaterialExpressionMultiply,value,blended,-265,72)
    elif texture:
        sample=node(u.MaterialExpressionTextureSample,-800,130)
        sample.set_editor_property('texture',texture)
        mul=node(u.MaterialExpressionMultiply,-500,0)
        wire(value,mul,'A')
        wire(sample,mul,'B','RGB')
        value=mul
    if key=='Stars':
        # Align the halo to the real crescent, even when the camera moves.
        bounds=manifest['SM_Crescent']['bounds']
        center=[(lo+hi)*50 for lo,hi in zip(*bounds)]
        point=node(u.MaterialExpressionConstant3Vector,-1900,515)
        point.set_editor_property('constant',u.LinearColor(*center,1.))
        camera=node(u.MaterialExpressionCameraPositionWS,-1900,350)
        axis=pair(u.MaterialExpressionSubtract,camera,point,-1610,380)
        axis=wire(axis,node(u.MaterialExpressionNormalize,-1410,380))
        view=node(u.MaterialExpressionCameraVectorWS,-1420,640)
        alignment=pair(u.MaterialExpressionDotProduct,axis,view,-1180,395)
        pos=wire(alignment,node(u.MaterialExpressionSaturate,-967,404))
        falloff=node(u.MaterialExpressionPower,-790,430)
        falloff.set_editor_property('const_exponent',460.)
        wire(pos,falloff,'Base')
        color=node(u.MaterialExpressionConstant3Vector,-767,604)
        color.set_editor_property('constant',u.LinearColor(.092,.175,.286,1.))
        halo=pair(u.MaterialExpressionMultiply,color,falloff,-527,521)
        value=pair(u.MaterialExpressionAdd,value,halo,-396,219)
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
