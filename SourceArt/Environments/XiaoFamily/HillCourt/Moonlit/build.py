"""Unreal 5.8 Python commandlet, confined to Saved/Studio."""
import unreal as u,json
from pathlib import Path
studio=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert studio==Path(__file__).resolve().parents[5]/'Saved'/'Studio'
src=studio/'Input'
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
meshes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def fetch(name,ext):
    if ext=='glb' and A.does_asset_exist(dst+'/'+name):return A.load_asset(dst+'/'+name)
    t=u.AssetImportTask()
    t.filename=str(src/(name+'.'+ext)); t.destination_path=dst
    t.automated=True;t.save=False;t.replace_existing=True
    tools.import_asset_tasks([t])
    u.log(str(t.imported_object_paths))
    obj=A.load_asset(t.imported_object_paths[0])
    if ext=='glb':
        assert A.rename_loaded_asset(obj,dst+'/'+name)
    else:A.save_loaded_asset(obj,False)
    assert obj,name
    return obj
def mat(kind):
    name='M_'+kind
    m=A.load_asset(dst+'/'+name) if A.does_asset_exist(dst+'/'+name) else tools.create_asset(name,dst,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(m)
    m.set_editor_property('two_sided',True)
    unlit=kind in ['Overlook','Glow','Crown','Breeze','Spray']
    if unlit:m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    def node(cls,x,y):return M.create_material_expression(m,cls,x,y)
    def link(a,b,key):
        assert M.connect_material_expressions(a,'',b,key)
    def scale(a,val,x,y):
        n=node(u.MaterialExpressionMultiply,x,y)
        link(a,n,'A')
        if type(val) in (float,int):n.set_editor_property('const_b',val)
        else:link(val,n,'B')
        return n
    col=node(u.MaterialExpressionVertexColor,-1190,0)
    col=scale(col,col,-935,0)
    if kind in ['Crag','Loam','Grain','Overlook','Bark','Crown','Spray']:
        tex=node(u.MaterialExpressionTextureSample,-920,215)
        tex.set_editor_property('texture',fetch('T_'+kind,'png'))
        col=tex if kind in ['Loam','Overlook'] else scale(col,tex,-625,60)
    if kind=='Spray':
        m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
        assert M.connect_material_property(tex,'A',u.MaterialProperty.MP_OPACITY_MASK)
    if kind=='Crown':col=scale(col,1.89,-468,30)
    if not unlit:
        assert M.connect_material_property(col,'',u.MaterialProperty.MP_BASE_COLOR)
        rough=node(u.MaterialExpressionConstant,-280,400)
        rough.set_editor_property('r',.86)
        M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    gain={'Overlook':.87,'Glow':1.55,'Loam':.28,'Grain':.55,'Plain':.39,'Crag':.58,'Spray':.86,'Bark':.62,'Crown':.88,'Breeze':.71}[kind]
    assert M.connect_material_property(scale(col,gain,-310,135),'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    if kind=='Breeze':
        def append(cls,x,y):
            return node(cls,x,y+780)
        uv=append(u.MaterialExpressionTextureCoordinate,-1400,0)
        mask=append(u.MaterialExpressionComponentMask,-1190,0)
        for ch in 'rgba':mask.set_editor_property(ch,ch=='r')
        link(uv,mask,'')
        timer=append(u.MaterialExpressionTime,-1400,180)
        clock=scale(timer,.136,-1190,960)
        phase=append(u.MaterialExpressionAdd,-965,55)
        link(mask,phase,'A')
        link(clock,phase,'B')
        shift=append(u.MaterialExpressionAdd,-260,64)
        for idx,(which,delta) in enumerate([(u.MaterialExpressionSine,(19,-11,13)),(u.MaterialExpressionCosine,(6,9,18))]):
            wave=append(which,-790,idx*313)
            link(phase,wave,'')
            vec=append(u.MaterialExpressionConstant3Vector,-790,idx*313+122)
            vec.set_editor_property('constant',u.LinearColor(*delta,1))
            link(scale(wave,vec,-505,840+idx*312),shift,'AB'[idx])
        assert M.connect_material_property(shift,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    M.recompile_material(m)
    A.save_loaded_asset(m,False)
    return m
def spawn(cls,pos,name,rot=(0,0,0)):
    obj=actors.spawn_actor_from_class(cls,u.Vector(*pos),u.Rotator(*rot))
    obj.set_actor_label(name)
    return obj
def build():
    path=dst+'/L_Moonlit'
    if A.does_asset_exist(path):
        assert level.load_level(path)
        for o in actors.get_all_level_actors():
            if isinstance(o,(u.StaticMeshActor,u.DirectionalLight,u.PostProcessVolume)):actors.destroy_actor(o)
    else:assert level.new_level(path,False)
    manifest=json.loads((src/'meshes.json').read_text())
    mats={k:mat(k) for k in sorted({v['surface'] for v in manifest.values()})}
    for name,info in manifest.items():
        mesh=fetch(name,'glb')
        settings=mesh.get_editor_property('nanite_settings')
        settings.set_editor_property('enabled',False)
        mesh.set_editor_property('nanite_settings',settings)
        mesh.set_material(0,mats[info['surface']])
        body=mesh.get_editor_property('body_setup')
        body.set_editor_property('agg_geom',u.KAggregateGeom())
        body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        A.save_loaded_asset(mesh,False)
        if name=='SM_TrainingTarget':continue
        obj=spawn(u.StaticMeshActor,(0,0,0),name)
        comp=obj.static_mesh_component
        comp.set_static_mesh(mesh)
        if name=='SM_Breeze':comp.set_editor_property('bounds_scale',1.5)
        comp.set_collision_profile_name('NoCollision')
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        obj.set_actor_enable_collision(False)
        comp.set_cast_shadow(name in ['SM_Camphor','SM_Crags','SM_Canopy'])
    for label,pitch,yaw,intensity,rgb,shadow in [
        ('Moon',-46,124,2.44,(126,179,255),True),
        ('ShoulderRim',-8,86,3.3,(73,145,255),False),
        ('Bounce',-32,-72,1.16,(141,181,250),False)]:
        light=spawn(u.DirectionalLight,(0,0,730),label,(0,pitch,yaw))
        c=light.light_component
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_intensity(intensity)
        c.set_light_color(u.LinearColor(*(x/255 for x in rgb),1))
        c.set_cast_shadows(shadow)
        c.set_editor_property('atmosphere_sun_light',False)
        # Keep Moon the sole forward light for translucency, water and fog on rebuild.
        c.set_editor_property('forward_shading_priority',1 if label=='Moon' else 0)
    pp=spawn(u.PostProcessVolume,(0,0,0),'NightExposure')
    pp.set_editor_property('unbound',True)
    s=pp.get_editor_property('settings')
    for key,v in [('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL),('auto_exposure_bias',0.0),('auto_exposure_apply_physical_camera_exposure',False),('bloom_intensity',.36),('vignette_intensity',.24),('motion_blur_amount',0.)]:
        s.set_editor_property('override_'+key,True)
        s.set_editor_property(key,v)
    pp.set_editor_property('settings',s)
    A.save_directory(dst,True,True)
    assert level.save_current_level()
build()
