"""Isolated R2 UE 5.8 editor. Only read local copies of approved M1 assets."""
from pathlib import Path
import math, time, traceback, gc, json
import unreal as u
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert root.name=='R2' and Path(u.Paths.get_project_file_path()).stem=='R2Lab'
out=root/'Shots'
out.mkdir(exist_ok=True)
V,R=u.Vector,u.Rotator
env='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/'
qy='/Game/Doupo/Characters/XiaoYan/Teen/QingYi/'
folder='/Game/Doupo/VFX/VFX01/'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(env+'L_Moonlit')
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
world=editor.get_editor_world()
spawn=actors.spawn_actor_from_class
def console(cmd):
    u.SystemLibrary.execute_console_command(world,cmd)
for cmd in ['r.ScreenPercentage 100','r.MotionBlurQuality 0','r.AntiAliasingMethod 1','r.VSync 0','t.MaxFPS 0']:
    console(cmd)
def mesh(name,loc,rot=R()):
    a=actors.spawn_actor_from_object(u.load_asset(name),loc,rot)
    c=a.get_component_by_class(u.StaticMeshComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    c.set_cast_shadow(False)
    return a,c

target,tc=mesh(env+'SM_TrainingTarget',V(0,130,0),R(yaw=90))
body=actors.spawn_actor_from_object(u.load_asset(qy+'SK_XiaoYan_Teen_QingYi'),V(0,300,0),R(yaw=-90))
sk=body.get_component_by_class(u.SkeletalMeshComponent)
sk.set_mobility(u.ComponentMobility.MOVABLE)
sk.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
sk.set_update_animation_in_editor(True)
clips={k:u.load_asset(qy+'A_QY_'+k) for k in ['Burst','Pull','Punch1','Punch2','Punch3','Idle']}
thread,th=mesh('/Engine/BasicShapes/Cylinder',V())
th.set_material(0,u.load_asset(folder+'M_PullThread'))
ground,gcpt=mesh('/Engine/BasicShapes/Plane',V(0,130,3))
ground.set_actor_scale3d(V(2.9,2.9,1))
wave=gcpt.create_dynamic_material_instance(0,u.load_asset(folder+'M_GroundWave'))
camera=spawn(u.CameraActor,V(0,0,250))
cc=camera.get_component_by_class(u.CameraComponent)
cc.set_editor_property('constrain_aspect_ratio',False)
cc.set_field_of_view(68)
fx={}
for key in ['Qi','Pull','Impact','Punch']:
    actor=spawn(u.NiagaraActor,V(),R(yaw=90))
    comp=actor.get_component_by_class(u.NiagaraComponent)

    comp.set_auto_destroy(False)
    comp.set_force_solo(True)
    comp.set_asset(u.load_asset(folder+'NS_'+key))
    comp.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)
    comp.set_seek_delta(.001)
    fx[key]=comp
actors.select_nothing()
shots=[
('Punch',.002,98,'Punch1'),('Punch',.048,98,'Punch1'),('Punch',.093,66,'Punch3'),
('Impact',.002,170,'Burst'),('Impact',.050,170,'Burst'),('Impact',.129,170,'Burst'),
('Pull',.002,550,'Pull'),('Pull',.041,419,'Pull'),('Pull',.086,241,'Pull'),
('Arrive',0,220,'Pull'),('Interrupt',0,419,'Pull'),('Miss',0,500,'Burst'),
('Idle',0,98,'Punch1'),('Idle',0,170,'Burst'),('Qi',.092,550,'Pull'),
('Reset',0,550,'Idle'),('Punch',.002,72,'Punch2'),('Punch',.002,66,'Punch3'),('Idle',.002,550,'Pull'),('Idle',.05,170,'Burst'),('Idle',.002,98,'Punch1'),('Idle',.002,170,'Burst')]
def clear():
    th.set_visibility(False)
    gcpt.set_visibility(False)
    for c in fx.values():
        c.set_visibility(False)
        if c.is_active():
            c.set_age_update_mode(u.NiagaraAgeUpdateMode.TICK_DELTA_TIME)
            c.deactivate()
            c.advance_simulation(3,1.)
        c.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)

def place():
    key,age,d,clip=shots[i]
    clear()
    py=300 if clip=='Burst' else (130+d if clip.startswith('Punch') else 350)
    y=py-d
    body.set_actor_location(V(0,py,0),False,True)
    target.set_actor_location(V(0,y,0),False,True)
    t={'Burst':.28,'Pull':.18,'Punch1':.22,'Punch2':.20,'Punch3':.32,'Idle':0}[clip]
    sample=age if key=='Qi' else t+age if clip!='Pull' else t
    sk.play_animation(clips[clip],False)
    sk.set_play_rate(0.)
    sk.set_position(sample,False)
    sk.override_animation_data(clips[clip],False,False,sample,0.)
    u.log('R2 '+clip+' hands '+str([sk.get_socket_location(k).z for k in ['hand_l','hand_r']]))
    sk.set_update_animation_in_editor(False)
    sk.set_component_tick_enabled(True)
    hand=V(16,py-82,125)
    contact=V(0,y+32,130 if clip.startswith('Punch') else 117)
    if key=='Pull':
        end=V(0,y+26,110)
        thread.set_actor_location_and_rotation((hand+end)*.5,u.MathLibrary.make_rot_from_z(end-hand),False,True)
        thread.set_actor_scale3d(V(.36,.36,(hand-end).length()*.01))
        th.set_visibility(True)
    if key=='Impact':
        ground.set_actor_location(V(0,y,3),False,True)
        wave.set_scalar_parameter_value('Phase',age/.24)
        gcpt.set_visibility(True)
    if key in fx:
        c=fx[key]
        org=hand if key=='Qi' else V(0,-174,110) if key=='Pull' else contact
        c.get_owner().set_actor_location_and_rotation(org,R(yaw=-90 if key=='Qi' else 90),False,True)
        c.set_visibility(True)
        c.set_desired_age(0.)
        c.reinitialize_system()
        c.activate(True)
        c.set_desired_age(age)
        c.advance_simulation(1,age)
    if clip.startswith('Punch'):
        pos=V(317,py+85,179)
    elif d<=220:
        pos=V(304,py+141,180)
    else:
        pos=V(184,py+273,180)
    rot=u.MathLibrary.find_look_at_rotation(pos,V(0,(py+y)*.5,99))
    camera.set_actor_location_and_rotation(pos,rot,False,True)
    editor.set_level_viewport_camera_info(pos,rot)

def finish():
    u.unregister_slate_post_tick_callback(handle)
    for k in 'task fx actors editor world camera target tc body sk clips cc spawn actor asset comp thread th ground gcpt wave'.split():
        globals().pop(k,None)
    gc.collect()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
