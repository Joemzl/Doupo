"""UE 5.8 offscreen editor stage. Geometry is a color and occlusion proxy."""
from pathlib import Path
import time, traceback, json, math, random
import unreal as u

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert root.name=='VFX02' and Path(u.Paths.get_project_file_path()).stem=='MoonLab'
out=root/'Shots'
out.mkdir(exist_ok=True)
V,R=u.Vector,u.Rotator
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
world=editor.get_editor_world()
for a in actors.get_all_level_actors():
    a.set_is_temporarily_hidden_in_editor(True)
spawn=actors.spawn_actor_from_class
def console(cmd):
    u.SystemLibrary.execute_console_command(world,cmd)
for cmd in ['r.EyeAdaptationQuality 0','r.DefaultFeature.AutoExposure 0','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.AntiAliasingMethod 1','r.Lumen.DiffuseIndirect.Allow 0','r.VSync 0','t.MaxFPS 0']:
    console(cmd)
for yaw,pitch,intensity,color in [(120,-38,4.8,(.55,.74,1)),(-60,-25,1.65,(.88,.85,1)),(-150,25,.78,(.52,.63,.94))]:
    light=spawn(u.DirectionalLight,V(0,0,-500),R(pitch=pitch,yaw=yaw))
    c=light.get_component_by_class(u.DirectionalLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(intensity)
    c.set_light_color(u.LinearColor(*color,1))
    c.set_cast_shadows(False)
basic=u.load_asset('/Engine/BasicShapes/BasicShapeMaterial')
mats={}
def shape(mesh,loc,scale,color,rot=R()):
    a=actors.spawn_actor_from_object(u.load_asset('/Engine/BasicShapes/'+mesh),V(*loc),rot)
    c=a.get_component_by_class(u.StaticMeshComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(V(*scale)*.01)
    if color not in mats:
        m=c.create_dynamic_material_instance(0,basic)
        m.set_vector_parameter_value('Color',u.LinearColor(*color,1))
        mats[color]=m
    c.set_material(0,mats[color])
    return a

def ball(loc,scale,color,rot=R()):
    return shape('Sphere',loc,scale,color,rot)

def rod(a,b,width,color):
    x,y=V(*a),V(*b)
    return shape('Cylinder',((x.x+y.x)*.5,(x.y+y.y)*.5,(x.z+y.z)*.5),(width,width,(x-y).length()),color,u.MathLibrary.make_rot_from_z(y-x))

navy=(.016,.038,.095)
blue=(.047,.105,.20)
teal=(.038,.154,.16)
trim=(.53,.59,.69)
gold=(.94,.45,.055)
skin=(.83,.46,.32)
wood=(.26,.107,.053)
rope=(.62,.32,.098)
shape('Cylinder',(0,0,-12),(1200,1200,24),(.29,.275,.28))
shape('Cylinder',(0,0,-35),(4000,4000,28),navy)
rng=random.Random(52)
for j in range(26):
    t=math.tau*j/26
    x,y=math.cos(t),math.sin(t)
    ball((x*1850,y*1850,0),(810,810,rng.uniform(760,1240)),blue)
    if y<-.3 or x<-.9:
        ball((x*630,y*630,22),(170,150,rng.uniform(120,235)),navy)
        shape('Cone',(x*1090,y*1090,80),(230,230,rng.uniform(480,860)),(.014,.052,.082))
for j in range(22):
    a=rng.random()*math.tau
    r=rng.uniform(385,560)
    ball((math.cos(a)*r,math.sin(a)*r,0),(rng.uniform(10,38),8,1),blue)
body=[
    ball((0,350,113),(47,32,66),teal),
    shape('Cylinder',(0,350,91),(36,30,8),gold),
    shape('Cylinder',(0,350,80),(39,32,14),teal),
    shape('Cylinder',(0,350,74),(40,33,3),trim),
    shape('Cylinder',(0,350,140),(27,27,11),teal),
    ball((0,348,155),(28,27,33),skin),
    ball((0,353,161),(32,31,31),navy),
    rod((19,350,130),(27,314,114),16,teal),
    rod((27,314,114),(28,302,115),17,trim),
    rod((28,302,115),(28,285,116),10,skin),
    ball((28,280,116),(11,8,18),skin),
    rod((-19,350,130),(-32,354,106),15,teal),
    rod((-32,354,106),(-28,343,101),16,trim),
    rod((-28,343,101),(-19,325,104),10,skin),
    rod((-14,357,92),(-26,364,55),5,gold)]
for side in [-1,1]:
    x=side*19
    body.extend([rod((side*9,350,79),(x,350-side*10,47),18,navy),
                 rod((x,350-side*10,47),(x*1.3,350-side*19,17),15,navy),
                 rod((x*1.3,350-side*19,21),(x*1.3,350-side*19,12),17,trim),
                 ball((x*1.3,345-side*19,7),(16,28,14),navy)])
bases=[obj.get_actor_location() for obj in body]
targets=[shape('Cylinder',(0,0,80),(52,52,160),wood),
         shape('Cube',(0,0,8),(79,64,16),wood),
         shape('Cylinder',(0,0,160),(48,48,1),rope)]
for z in range(94,125,5):
    targets.append(shape('Cylinder',(0,0,z),(54,54,4.6),rope))
targets.append(rod((25,12,111),(32,17,74),5,(.68,.036,.008)))
tbases=[o.get_actor_location() for o in targets]
thread=shape('Cylinder',(0,0,0),(1,1,1),navy)
thread.get_component_by_class(u.StaticMeshComponent).set_material(0,u.load_asset('/Game/Doupo/VFX/VFX01/M_PullThread'))
camera=spawn(u.CameraActor,V(0,0,250))
cc=camera.get_component_by_class(u.CameraComponent)
cc.set_editor_property('constrain_aspect_ratio',False)
fx={}
for key,loc,yaw in [('Qi',(28,268,116),-90),('Pull',(0,-174,110),90),('Impact',(0,160,110),-90)]:
    asset=u.load_asset('/Game/Doupo/VFX/VFX01/NS_'+key)
    actor=spawn(u.NiagaraActor,V(*loc),R(yaw=yaw))
    comp=actor.get_component_by_class(u.NiagaraComponent)
    comp.set_auto_activate(False)
    comp.set_auto_destroy(False)
    comp.set_asset(asset)
    comp.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)
    comp.set_seek_delta(.001)
    fx[key]=comp
actors.select_nothing()
shots=[
    ('Qi',.025,-200,'side'),('Qi',.118,-200,'side'),
    ('Pull',.035,-88,'side'),('Pull',.075,40,'side'),
    ('Arrive',0,130,'side'),('Impact',.048,130,'side'),('Impact',.135,130,'side'),
    ('Miss',0,-200,'free'),('Pull',.055,-24,'free'),('Interrupt',0,-24,'free'),
    ('Impact',.048,130,'free'),('Reset',0,-200,'free'),
    ('Pull',.055,-24,'lock'),('Impact',.048,130,'lock'),
    ('Impact',.048,130,'offset'),('Qi',.07,-200,'free'),('Impact',.048,130,'free'),('Qi',.156,-200,'side'),('Reset',0,-200,'free'),('Idle',0,130,'free'),('Interrupt',0,-24,'free')]
def clear():
    thread.set_is_temporarily_hidden_in_editor(True)
    for c in fx.values():
        c.set_visibility(False)
        # A frozen DesiredAge does not drain on Deactivate alone.
        if c.is_active():
            c.set_age_update_mode(u.NiagaraAgeUpdateMode.TICK_DELTA_TIME)
            c.deactivate()
            c.advance_simulation(3,1.)
        c.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)

def place():
    key,age,y,view=shots[i]
    clear()
    for o,p in zip(targets,tbases):
        o.set_actor_location(p+V(0,y,0),False,True)
    dy=-50 if key in ('Impact','Miss','Idle') else 0
    for obj,p in zip(body,bases):
        obj.set_actor_location(p+V(0,dy,0),False,True)
    if key=='Pull':
        hand,contact=V(28,278,116),V(0,y+27,110)
        thread.set_actor_location_and_rotation((hand+contact)*.5,u.MathLibrary.make_rot_from_z(hand-contact),False,True)
        thread.set_actor_scale3d(V(.019,.019,(hand-contact).length()*.01))
        thread.set_is_temporarily_hidden_in_editor(False)
    if key in fx:
        c=fx[key]
        c.set_visibility(True)
        c.set_desired_age(0)
        c.reinitialize_system()
        c.activate(True)
        c.set_desired_age(age)
        c.advance_simulation(1,age)
    if view=='side':
        rot=R(yaw=166,pitch=-10)
        wide=key=='Pull'
        pos=V(0,75 if wide else 218,99)-u.MathLibrary.get_forward_vector(rot)*(935 if wide else 520)
        cc.set_field_of_view(45)
    else:
        rot=R(yaw=-90,pitch=-14)
        pos=V(95 if view=='offset' else 45,350+dy,170)-u.MathLibrary.get_forward_vector(rot)*(580 if view=='lock' else 480)
        if view=='lock':
            rot=u.MathLibrary.find_look_at_rotation(pos,V(0,y,100))
        cc.set_field_of_view(68)
    camera.set_actor_location_and_rotation(pos,rot,False,True)
    editor.set_level_viewport_camera_info(pos,rot)

def finish():
    u.unregister_slate_post_tick_callback(handle)
    import gc
    for k in 'task fx actors editor world camera target a light c cc spawn actor asset comp body bases thread targets tbases mats basic o rot'.split():
        globals().pop(k,None)
    gc.collect()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
