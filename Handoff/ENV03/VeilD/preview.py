"""Run only against the isolated ENV-03 stage. No level or source asset saves."""
import unreal as u
import traceback
from pathlib import Path

stage = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
here = Path(__file__).resolve().parent
assert stage == here.parents[2]/'Saved/ENV03/VeilD_Check/Lab'
court = '/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/'
trial = '/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/'
editor = u.EditorAssetLibrary
M = u.MaterialEditingLibrary

def load(path):
    asset = editor.load_asset(path)
    assert asset, path
    return asset

def build(test):
    name = 'M_TrainingTarget_Veil' if test else 'M_TrainingTarget_ReferenceC'
    assert not editor.does_asset_exist(court + name)
    mat = u.AssetToolsHelpers.get_asset_tools().duplicate_asset(
        name, court.rstrip('/'), load(court + 'M_TrainingTarget'))
    assert mat
    mat.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('translucency_lighting_mode',
                            u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    mat.set_editor_property('two_sided', False)
    mat.set_editor_property('translucency_pass', u.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    opacity = M.create_material_expression(mat,u.MaterialExpressionCustom,-390,685)
    controls = {
        'PosCm': u.MaterialExpressionWorldPosition,
        'CenterCm': u.MaterialExpressionObjectPositionWS,
        'CamCm': u.MaterialExpressionCameraPositionWS,
        'OcclusionFade': u.MaterialExpressionScalarParameter
    }
    if test:
        controls['ST']=u.MaterialExpressionTextureCoordinate
    slots = []
    for label in controls:
        item = u.CustomInput()
        item.set_editor_property('input_name',label)
        slots.append(item)
    opacity.set_editor_property('inputs',slots)
    opacity.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1)
    opacity.set_editor_property('description','ENV03 stationary occlusion')
    opacity.set_editor_property('code',((here/'opacity.ush') if test else (here.parents[2]/'Handoff/ENV03/Veil/opacity.ush')).read_text(encoding='utf8'))
    for j,(label,kind) in enumerate(controls.items()):
        node = M.create_material_expression(mat,kind,-930,575+j*150)
        if label == 'OcclusionFade':
            node.set_editor_property('parameter_name',label)
            node.set_editor_property('default_value',1.)
            param=node
        assert M.connect_material_expressions(node,'',opacity,label),label
    assert M.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY)
    if test:
        diffuse=M.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
        assert diffuse
        normal=M.create_material_expression(mat,u.MaterialExpressionPixelNormalWS,-620,427)
        enrich=M.create_material_expression(mat,u.MaterialExpressionCustom,-250,350)
        inputs=[]
        for label in ('Wood','N','OcclusionFade'):
            slot=u.CustomInput()
            slot.set_editor_property('input_name',label)
            inputs.append(slot)
        enrich.set_editor_property('inputs',inputs)
        enrich.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
        enrich.set_editor_property('description','UE08 unshadowed fill')
        enrich.set_editor_property('code',(here/'fill.ush').read_text(encoding='utf8'))
        for label,source in zip(('Wood','N','OcclusionFade'),(diffuse,normal,param)):
            assert M.connect_material_expressions(source,'',enrich,label)
        assert M.connect_material_property(enrich,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    M.recompile_material(mat)
    if test:
        assert editor.save_loaded_asset(mat,False)
    u.log('VEIL Saved ' + mat.get_path_name())
    return mat

def capture():
    global actors, levels, lens, camera, mesh, hero, counter, index, out, handle, candidate, original
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level(court+'L_Moonlit')
    global jobs,mid
    candidate=build(True)
    old=build(False)
    out = stage/'Shots'
    out.mkdir(exist_ok=False)
    dummy = actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,-200,0))
    mesh = dummy.static_mesh_component
    mesh.set_static_mesh(load(court+'SM_TrainingTarget'))
    mesh.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    original = mesh.get_material(0)
    assert original == load(court+'M_TrainingTarget')
    actor = actors.spawn_actor_from_class(u.SkeletalMeshActor,
        u.Vector(68.166,-254.9889,0.),u.Rotator(0,0,-31.818))
    hero = actor.skeletal_mesh_component
    hero.set_skeletal_mesh_asset(load(trial+'FitB_v03/SK_QY_FitB03f'))
    hero.set_animation_mode(u.AnimationMode.ANIMATION_BLUEPRINT)
    anim = load(trial+'FitA_v01/A_QY_Idle')
    hero.override_animation_data(anim,False,False,0.,1.)
    hero.set_animation(anim)
    hero.set_position(0.,False)
    hero.override_animation_data(anim,False,False,0.,1.)
    u.log('VEIL Idle '+anim.get_path_name()+' '+str(hero.get_socket_location('pelvis')))
    camera = actors.spawn_actor_from_class(u.CameraActor,
        u.Vector(-263.209,12.396,244.026),u.Rotator(0,-14,-27.3848))
    lens = camera.camera_component
    lens.set_field_of_view(83.9329)
    lens.set_aspect_ratio(16/9)
    levels.pilot_level_actor(camera)
    mid={'C':mesh.create_dynamic_material_instance(0,old),
         'D':mesh.create_dynamic_material_instance(0,candidate)}
    mesh.set_material(0,original)
    jobs=[]
    for label,eye,pitch,yaw in [
        ('Hold',(-241.539,37.220,244.026),-14.,-31.82),
        ('Back',(-238.022,-512.405,281.349),-19.881,52.323),
        ('Park',(-263.209,12.396,244.026),-14.,-27.3848),
        ('High',(-241.539,37.220,370.),-35.,-36.),
        ('Low',(-241.539,37.220,64.),5.,-36.),
        ('Knot',(154.,93.,214.),-19.,-117.72)]:
        series=['O','C074','D074','D1000']
        if label=='Hold':
            series=['O','C053','C074','C1000','D053','D189','D500','D1000','D741','D500b','D259','D074','O2']
        if label=='Park':
            series=['O','C1000','D1000']
        jobs.extend((label+'_'+step,step,eye,pitch,yaw) for step in series)
    index = counter = 0
    handle = u.register_slate_post_tick_callback(tick)

def tick(dt):
    global index,counter,task
    try:
        name,step,eye,pitch,yaw=jobs[index]
        if not counter:
            camera.set_actor_location_and_rotation(u.Vector(*eye),u.Rotator(0,pitch,yaw),False,True)
            material=original
            if step[0]!='O':
                material=mid[step[0]]
                value={'053':.05251,'074':.07407,'189':.18861}.get(step[1:],int(step[1:].rstrip('b'))/1000.)
                material.set_scalar_parameter_value('OcclusionFade',value)
            mesh.set_material(0,material)
            u.log('VEIL '+name)
            u.log('VEIL view '+str(camera.get_actor_location())+' '+str(camera.get_actor_rotation()))
        counter += 1
        ready = 150 if index == 0 else 9
        path = out/(name+'.png')
        if counter == ready:
            for bone in ('pelvis','hand_l','hand_r','foot_l','foot_r'):
                u.log('VEIL '+bone+' '+str(hero.get_socket_location(bone)))
            u.log('VEIL shot '+mesh.get_material(0).get_path_name())
            task = u.AutomationLibrary.take_high_res_screenshot(
                1280,720,str(path),camera=camera,delay=0.)
        if counter > ready+3 and path.exists() and task:
            counter = 0
            index += 1
            if index == len(jobs):
                u.log('VEIL COMPLETE')
                u.unregister_slate_post_tick_callback(handle)
                u.SystemLibrary.quit_editor()
        if counter > ready+500:
            raise TimeoutError(str(path))
    except Exception:
        u.log_error(traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle)
        u.SystemLibrary.quit_editor()

try:
    capture()
except Exception:
    u.log_error(traceback.format_exc())
    u.SystemLibrary.quit_editor()
