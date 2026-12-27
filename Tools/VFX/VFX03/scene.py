"""Transient instrumented stage, no saved level or production art."""
from pathlib import Path
import math, time, traceback, gc, json
import unreal as u
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert Path(u.Paths.get_project_file_path()).stem=='VFX03Lab'
out=root.parent/'Shots'
out.mkdir(exist_ok=True)
V,R=u.Vector,u.Rotator
folder='/Game/Doupo/FX/VFX03/'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Engine/Maps/Entry')
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
world=editor.get_editor_world()
spawn=actors.spawn_actor_from_class
def console(cmd):
    u.SystemLibrary.execute_console_command(world,cmd)
for cmd in ['r.ScreenPercentage 100','r.MotionBlurQuality 0','r.AntiAliasingMethod 1','r.VSync 0','t.MaxFPS 0','r.EyeAdaptationQuality 0']:
    console(cmd)
def mesh(name,mat,pos,scale):
    a=actors.spawn_actor_from_object(u.load_asset('/Engine/BasicShapes/'+name),pos,R())
    c=a.get_component_by_class(u.StaticMeshComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    c.set_cast_shadow(False)
    a.set_actor_scale3d(scale)
    c.set_material(0,u.load_asset(('/Game/Lab/M_' if not mat.startswith('M_') else folder)+mat))
    return a,c
mesh('Cube','Night',V(-690,0,380),V(.5,60,10))
mesh('Plane','Stone',V(),V(30,60,1))
target,_=mesh('Cylinder','Wood',V(),V(.52,.52,1.6))
wrap,_=mesh('Cylinder','Wrap',V(),V(.53,.53,.45))
body,_=mesh('Cylinder','Cloth',V(0,350,78),V(.46,.46,1.56))
palm,_=mesh('Sphere','Palm',V(),V(.14,.19,.16))
thread,th=mesh('Cylinder','M_PullThread',V(),V(1,1,1))
ground,gcpt=mesh('Plane','M_GroundWave',V(),V(2.35,2.35,1))
wave=gcpt.create_dynamic_material_instance(0,u.load_asset(folder+'M_GroundWave'))
camera=spawn(u.CameraActor,V(0,0,250))
cc=camera.get_component_by_class(u.CameraComponent)
cc.set_editor_property('constrain_aspect_ratio',False)
cc.set_field_of_view(68)
fx={}
for key in ['Qi','Pull','Impact','Punch','Palm','Step']:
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
('Punch',.002,108,'One'),('Punch',.022,82,'Two'),('Punch',.002,66,'Three'),
('Impact',.002,170,'First'),('Impact',.024,170,'Squeeze'),('Impact',.109,170,'Release'),
('Pull',.002,543.6,'Start'),('Pull',.045,406,'Travel'),('Pull',.086,274.8,'Near'),
('Arrive',0,220,'Off'),('Palm',.018,220,'Hit'),('Miss',0,170,'Off'),
('Step',.048,140,'Land'),('Step',.034,140,'Back'),('Qi',.094,550,'Windup'),
('Reset',0,550,'Off'),('Pull',.045,406,'Travel'),('Blocked',0,406,'Off'),
('Impact',.060,170,'Burst'),('Reset',0,170,'Off'),('Punch',.002,108,'One'),('Reset',0,108,'Off'),
('Palm',.02,220,'Close'),('Reset',0,220,'Off'),('Step',.036,140,'Jump'),('Reset',0,140,'Off'),
('Pull',.045,406,'BeforeF5'),('Reset',0,406,'Off')]
def clear():
    th.set_visibility(False)
    gcpt.set_visibility(False)
    wave.set_scalar_parameter_value('Phase',0.)
    for c in fx.values():
        c.set_visibility(False)
        if c.is_active():
            c.set_age_update_mode(u.NiagaraAgeUpdateMode.TICK_DELTA_TIME)
            c.deactivate()
            c.advance_simulation(3,1.)
        c.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)
def place():
    key,age,d,label=shots[i]
    clear()
    y=350-d
    hand=V(0,350-min(82,d-37),119)
    end=V(0,y+26,110)
    palm.set_actor_location(hand,False,True)
    target.set_actor_location(V(0,y,80),False,True)
    wrap.set_actor_location(V(0,y,112),False,True)
    if key=='Pull':
        fx[key].set_variable_position('User.Start',hand)
        fx[key].set_variable_position('User.End',end)
        hand,valid=fx[key].get_variable_position('User.Start')
        assert valid
        end,valid=fx[key].get_variable_position('User.End')
        assert valid
        thread.set_actor_location_and_rotation((hand+end)*.5,u.MathLibrary.make_rot_from_z(end-hand),False,True)
        thread.set_actor_scale3d(V(.36,.36,(hand-end).length()*.01))
        th.set_visibility(True)
    if key=='Impact':
        ground.set_actor_location(V(0,y,3),False,True)
        wave.set_scalar_parameter_value('Phase',age/.24)
        gcpt.set_visibility(True)
    if key in fx:
        c=fx[key]
        if key=='Punch':
            c.set_variable_int('User.Combo',{'One':1,'Two':2,'Three':3}[label])
        org={'Qi':hand,'Pull':V(0,-174,110),'Step':V(24,322,6)}.get(key,V(0,y+31,119))
        c.get_owner().set_actor_location_and_rotation(org,R(yaw=-90 if key=='Qi' else 90),False,True)
        scale={'One':.84,'Two':.94,'Back':.76,'Jump':.55}.get(label,1.)
        if key=='Punch':
            combo,valid=c.get_variable_int('User.Combo')
            assert valid and 1<=combo<=3
            scale=(.84,.94,1.)[combo-1]
        c.set_world_scale3d(V(scale,scale,scale))
        c.set_visibility(True)
        c.set_desired_age(0.)
        c.reinitialize_system()
        c.activate(True)
        c.set_desired_age(age)
        c.advance_simulation(1,age)
    point=V(0,350-d*.5,77)
    pos=point+V(max(312,d*.85),max(73,d*.44),64)
    rot=u.MathLibrary.find_look_at_rotation(pos,point)
    camera.set_actor_location_and_rotation(pos,rot,False,True)
    editor.set_level_viewport_camera_info(pos,rot)

def finish():
    u.unregister_slate_post_tick_callback(handle)
    for k in 'task fx actors editor world camera target wrap body palm cc spawn actor comp thread th ground gcpt wave _'.split():
        globals().pop(k,None)
    gc.collect()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
