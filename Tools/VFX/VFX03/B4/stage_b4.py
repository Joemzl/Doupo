"""VFX03Lab only. Sample the Wear3 hit in two views, with original Niagara/ground wave."""
from pathlib import Path
import unreal as u
base=Path(__file__).resolve().parent
src=base.parent/'scene.py'
exec(compile(src.read_text(encoding='utf8'),str(src),'exec'))
out=root.parent/'B4'/'UE'
out.mkdir(exist_ok=True,parents=True)
stroke,sc=mesh('Plane','M_BurstPalm',V(),V(1,1,1))
mid=sc.create_dynamic_material_instance(0,u.load_asset(folder+'M_BurstPalm'))
arm,ac=mesh('Cylinder','Cloth',V(),V(.135,.135,.6))
cc.set_field_of_view(83.9329)
actors.select_nothing()
# Directional camera, hand and impact location frozen at Wear3 f869. Real age is
# measured since first presentation. Niagara age follows the trial clock.
views={'Player':(V(233.144,847.977,255.312),R(pitch=-14,yaw=-109.226)),
       'Flank':(V(560,315,140),R(pitch=-4.594,yaw=180))}
# Separate additive pass. Match the changing Wear3 eye during the 90 ms flash.
player_tail=[views['Player'],(V(238.524,833.625,258.012),R(pitch=-14,yaw=-109.765)),
             (V(243.268,823.887,257.282),R(pitch=-14,yaw=-110.237))]
tests=[('A',0),('B',0),('B33',1/30),('B67',2/30),('B100',.1),
       ('Reset',0),('Miss',0),('B_again',0),('Interrupt',0)]
cases=[(k,label,t) for k in views for label,t in tests]
cases.extend((key,'Layer'+str(f),f/30) for key in views for f in range(3))
def place_b4():
    key,label,age=cases[i]
    clear()
    sc.set_visibility(False)
    mid.set_scalar_parameter_value('Gain',0.)
    isolated=label.startswith('Layer')
    if isolated:
        for obj in actors.get_all_level_actors():
            if obj!=stroke:
                for part in obj.get_components_by_class(u.StaticMeshComponent):
                    part.set_visibility(False)
    eye,rot=player_tail[int(label[-1])] if isolated and key=='Player' else views[key]
    camera.set_actor_location_and_rotation(eye,rot,False,True)
    editor.set_level_viewport_camera_info(eye,rot)
    hit=not isolated and label not in ['Miss','Reset','Interrupt']
    y=-100 if label=='Miss' else 230
    target.set_actor_location(V(0,y,80),False,True)
    wrap.set_actor_location(V(0,y,112),False,True)
    body.set_actor_location(V(0,400,78),False,True)
    h=V(3.235,321.546,121.021)
    palm.set_actor_location(h,False,True)
    shoulder=V(18.,388.,124.)
    arm.set_actor_location_and_rotation((h+shoulder)*.5,u.MathLibrary.make_rot_from_z(h-shoulder),False,True)
    arm.set_actor_scale3d(V(.13,.13,(h-shoulder).length()*.01))
    if not hit and not isolated: return
    end=V(0,261,117)
    if hit:
        combat=.001+min(age,.07)*.05+max(0.,age-.07)
        ground.set_actor_location(V(0,y,3),False,True)
        wave.set_scalar_parameter_value('Phase',combat/.24)
        gcpt.set_visibility(True)
        c=fx['Impact']
        c.get_owner().set_actor_location_and_rotation(end,R(yaw=90),False,True)
        c.set_visibility(True)
        c.set_desired_age(0.)
        c.reinitialize_system()
        c.activate(True)
        c.set_desired_age(.002+combat)
        c.advance_simulation(1,.002+combat)
    if not (label.startswith('B') or isolated) or age>=.09: return
    length=(end-h).length()
    x=(end-h)*(1./length)
    # Measured from the frame's view projection, normalized to 1280 px.
    pixels=25.50 if key=='Player' else 77.14
    w=max(0.,min(1.,(pixels-12.)/44.))
    span=min(length-14.,52.)*(.70+.30*w)
    center=h+x*(9.+span*.5)
    stroke.set_actor_location_and_rotation(center,u.MathLibrary.make_rot_from_xz(x,eye-center),False,True)
    stroke.set_actor_scale3d(V(span*.01,.24,1.))
    mid.set_scalar_parameter_value('Phase',age/.09)
    mid.set_scalar_parameter_value('Gain',.24+.76*w)
    sc.set_visibility(True)
def close_b4():
    for key in ['sc','mid','stroke','arm','ac']:
        globals().pop(key,None)
    finish()
def tick_b4(dt):
    global i,task,ticks
    try:
        ticks+=1
        if time.monotonic()-start>210:raise TimeoutError()
        if ticks==220 and i==0:place_b4()
        if task:
            if not task.is_task_done():return
            u.log('VFX03 B4 shot '+str(cases[i]))
            i+=1
            if i==len(cases):close_b4();return
            ticks,task=0,None
            place_b4()
        elif ticks>(280 if i==0 else 24):
            key,label,age=cases[i]
            hit=not label.startswith('Layer') and label not in ('Miss','Reset','Interrupt')
            assert gcpt.is_visible()==hit and not th.is_visible()
            assert fx['Impact'].is_active()==hit
            assert sc.is_visible()==(label.startswith(('B','Layer')) and age<.090)
            task=u.AutomationLibrary.take_high_res_screenshot(1280,720,str(out/(key+'_'+label+'.png')),camera=camera,delay=.12)
    except Exception:
        u.log_error(traceback.format_exc())
        close_b4()
i,ticks,task,start=0,0,None,time.monotonic()
sc.set_visibility(False)
u.EditorPythonScripting.set_keep_python_script_alive(True)
handle=u.register_slate_post_tick_callback(tick_b4)
