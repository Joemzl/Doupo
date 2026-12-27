"""Run only against the isolated ENV-03 stage. No level or source asset saves."""
import unreal as u
import traceback
from pathlib import Path

stage = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
here = Path(__file__).resolve().parent
assert stage.parent == here.parents[2]/'Saved/ENV03' and stage.name in {'VeilB','VeilC','VeilD'}
court = '/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/'
trial = '/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/'
editor = u.EditorAssetLibrary
M = u.MaterialEditingLibrary

def load(path):
    asset = editor.load_asset(path)
    assert asset, path
    return asset

def build():
    name = 'M_TrainingTarget_Veil'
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
    slots = []
    for label in controls:
        item = u.CustomInput()
        item.set_editor_property('input_name',label)
        slots.append(item)
    opacity.set_editor_property('inputs',slots)
    opacity.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1)
    opacity.set_editor_property('description','ENV03 stationary occlusion')
    opacity.set_editor_property('code',(here/'opacity.ush').read_text(encoding='utf8'))
    for j,(label,kind) in enumerate(controls.items()):
        node = M.create_material_expression(mat,kind,-930,575+j*150)
        if label == 'OcclusionFade':
            node.set_editor_property('parameter_name',label)
            node.set_editor_property('default_value',1.)
        assert M.connect_material_expressions(node,'',opacity,label),label
    assert M.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY)
    M.recompile_material(mat)
    assert editor.save_loaded_asset(mat,False)
    u.log('VEIL Saved ' + mat.get_path_name())
    return mat

def capture():
    global actors, levels, lens, camera, mesh, hero, counter, index, out, handle, candidate, original
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level(court+'L_Moonlit')
    candidate = build()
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
    index = counter = 0
    handle = u.register_slate_post_tick_callback(tick)

def tick(dt):
    global index,counter,task
    try:
        name = ['Original','Veil'][index]
        if not counter:
            mesh.set_material(0,original if index == 0 else candidate)
            u.log('VEIL view '+str(camera.get_actor_location())+' '+str(camera.get_actor_rotation()))
        counter += 1
        ready = 200 if index == 0 else 60
        path = out/(name+'.png')
        if counter == ready:
            for bone in ('pelvis','hand_l','hand_r','foot_l','foot_r'):
                u.log('VEIL '+bone+' '+str(hero.get_socket_location(bone)))
            u.log('VEIL shot '+mesh.get_material(0).get_path_name())
            task = u.AutomationLibrary.take_high_res_screenshot(
                1280,720,str(path),camera=camera,delay=0.)
        if counter > ready+10 and path.exists() and task:
            counter = 0
            index += 1
            if index == 2:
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
