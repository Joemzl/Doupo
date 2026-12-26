"""Build a transient UE editor stage, then photograph fixed Niagara ages."""
from pathlib import Path
import time, traceback
import unreal as u

assert Path(u.Paths.get_project_file_path()).stem == 'QiLab'
out = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Shots'
out.mkdir(exist_ok=True)
V,R = u.Vector,u.Rotator
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
world=editor.get_editor_world()
for a in actors.get_all_level_actors():
    a.set_is_temporarily_hidden_in_editor(True)
spawn=actors.spawn_actor_from_class
for yaw,pitch,intensity in [(150,-40,1.3),(-60,-20,.55),(60,30,.25)]:
    light=spawn(u.DirectionalLight,V(0,0,-500),R(pitch=pitch,yaw=yaw))
    c=light.get_component_by_class(u.DirectionalLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(intensity)
    c.set_cast_shadows(False)
for cmd in ['r.EyeAdaptationQuality 0','r.DefaultFeature.AutoExposure 0','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.AntiAliasingMethod 1','r.Lumen.DiffuseIndirect.Allow 0']:
    u.SystemLibrary.execute_console_command(world,cmd)

def shape(mesh,loc,scale):
    a=actors.spawn_actor_from_object(u.load_asset('/Engine/BasicShapes/'+mesh),V(*loc))
    a.get_component_by_class(u.StaticMeshComponent).set_mobility(u.ComponentMobility.MOVABLE)
    a.set_actor_scale3d(V(*scale)*.01)
    return a

shape('Cylinder',(0,0,-12),(1200,1200,24))
body=[shape('Cylinder',(0,350,69),(45,45,138)),
shape('Sphere',(0,350,155),(34,34,34)),
shape('Cube',(16,314,116),(14,70,14)),
shape('Sphere',(16,278,116),(19,19,19))]
bases=[obj.get_actor_location() for obj in body]
thread=shape('Cylinder',(0,0,0),(1,1,1))
thread.get_component_by_class(u.StaticMeshComponent).set_material(0,u.load_asset('/Game/Doupo/VFX/VFX01/M_PullThread'))
target=shape('Cylinder',(0,-200,80),(52,52,160))
camera=spawn(u.CameraActor,V(0,0,250))
cc=camera.get_component_by_class(u.CameraComponent)
cc.set_editor_property('constrain_aspect_ratio',False)
fx={}
for key,loc,yaw in [('Qi',(16,268,116),-90),('Pull',(0,-174,110),90),('Impact',(0,158,110),-90)]:
    asset=u.load_asset('/Game/Doupo/VFX/VFX01/NS_'+key)
    actor=spawn(u.NiagaraActor,V(*loc),R(yaw=yaw))
    comp=actor.get_component_by_class(u.NiagaraComponent)
    comp.set_asset(asset)
    e=u.find_object(asset,'DirectionalBurst_1')
    u.log(str(e.get_editor_property('FixedBounds').export_text()))
    u.log(str(e.get_editor_property('SpawnInfos')[0].export_text()))
    u.log(str(e.get_editor_property('Modules')[0].get_editor_property('ColorDistribution').export_text()))
    comp.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)
    comp.set_seek_delta(.001)
    fx[key]=comp
actors.select_nothing()
shots=[('Qi',.085,-200),('Pull',.035,-88),('Pull',.075,40),('Impact',.055,130),('Impact',.14,130),('Miss',0,-200),('Pull',.055,-24),('Impact',.055,130),('Arrive',0,130)]
def place():
    key,age,y=shots[i]
    target.set_actor_location(V(0,y,80),False,True)
    dy=-50 if key in ('Impact','Miss') else 0
    for obj,p in zip(body,bases):
        obj.set_actor_location(p+V(0,dy,0),False,True)
    thread.set_is_temporarily_hidden_in_editor(key!='Pull')
    if key=='Pull':
        hand,contact=V(16,268,116),V(0,y+26,110)
        thread.set_actor_location_and_rotation((hand+contact)*.5,u.MathLibrary.make_rot_from_z(hand-contact),False,True)
        thread.set_actor_scale3d(V(.019,.019,(hand-contact).length()*.01))
    for k,c in fx.items():
        c.set_visibility(k==key)
        if k==key:
            c.activate(True)
            c.set_desired_age(age)
            c.advance_simulation(1,age)
    if i>=6 or key=='Miss':
        rot=R(yaw=-90,pitch=-14)
        pos=V(45,350+dy,170)-u.MathLibrary.get_forward_vector(rot)*480
        cc.set_field_of_view(68)
    else:
        rot=R(yaw=162,pitch=-12)
        pos=V(0,75 if key=='Pull' else 240,95)-u.MathLibrary.get_forward_vector(rot)*(940 if key=='Pull' else 540)
        cc.set_field_of_view(45)
    camera.set_actor_location_and_rotation(pos,rot,False,True)
    editor.set_level_viewport_camera_info(pos,rot)

def tick(dt):
    global i,task,ticks
    try:
        ticks+=1
        if time.monotonic()-start>240:
            raise TimeoutError()
        if ticks==90 and i==0: place()
        if task:
            if not task.is_task_done():
                return
            u.log('VFX01 shot '+str(shots[i]))
            i+=1
            if i==len(shots):
                finish()
                return
            ticks,task=0,None
            place()
        elif ticks>(120 if not i else 24):
            u.log(str([(k,c.is_active(),c.get_desired_age(),c.get_world_location()) for k,c in fx.items()]))
            path=out/f'{i+1}_{shots[i][0]}.png'
            task=u.AutomationLibrary.take_high_res_screenshot(960,540,str(path),camera=camera,delay=.15)
    except Exception:
        u.log_error(traceback.format_exc())
        finish()

def finish():
    u.unregister_slate_post_tick_callback(handle)
    import gc
    for k in 'task fx actors editor world camera target a light c cc spawn actor asset comp e body bases thread'.split():
        globals().pop(k,None)
    gc.collect()
    u.EditorPythonScripting.set_keep_python_script_alive(False)

i,ticks,task,start=0,0,None,time.monotonic()
u.EditorPythonScripting.set_keep_python_script_alive(True)
handle=u.register_slate_post_tick_callback(tick)
