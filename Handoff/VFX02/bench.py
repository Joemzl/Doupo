"""UE editor offscreen, three AB pairs at matched camera, single reusable slot per cue."""
from pathlib import Path
import unreal as u
base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
# Execute the shared transient stage in this editor script's namespace so finish() can release references.
exec(compile((base/'scene.py').read_text(encoding='utf8'),str(base/'scene.py'),'exec'))
import statistics
i=10
indices=[15,8,10]*3
capture_actor=spawn(u.SceneCapture2D,V(0,0,0))
capture=capture_actor.get_component_by_class(u.SceneCaptureComponent2D)
capture.set_editor_property('capture_every_frame',False)
capture.set_editor_property('capture_on_movement',False)
capture.set_editor_property('always_persist_rendering_state',True)
capture.set_editor_property('fov_angle',68.)
texture=u.RenderingLibrary.create_render_target2d(world,960,540)
capture.set_editor_property('texture_target',texture)
frames=0
run=-1
until=0
samples=[]
report=[]
began=time.perf_counter()
last=began
def close():
    u.unregister_slate_post_tick_callback(handle)
    import gc
    for k in 'task fx actors editor world camera target a light c cc spawn actor asset comp body bases thread targets tbases mats basic capture_actor capture texture'.split():
        globals().pop(k,None)
    gc.collect()
    u.EditorPythonScripting.set_keep_python_script_alive(False)

def tick(dt):
    global frames,run,last,until,i
    try:
        now=time.perf_counter()
        delta=(now-last)*1000
        last=now
        frames+=1
        assert now-began<240
        if frames>130:
            capture.capture_scene()
        if frames==130:
            capture_actor.set_actor_location_and_rotation(V(45,300,170)-u.MathLibrary.get_forward_vector(R(yaw=-90,pitch=-14))*480,R(yaw=-90,pitch=-14),False,True)
            place()
            console('fx.Niagara.DumpComponents')
        if frames==170:
            clear()
            for c in fx.values():
                c.set_age_update_mode(u.NiagaraAgeUpdateMode.TICK_DELTA_TIME)
                c.set_force_solo(True)
                c.set_visibility(True)
                c.activate(True)
                assert c.is_active()
        if frames==180:
            for c in fx.values():
                c.advance_simulation(100,.02)
            u.log('VFX02 natural '+str([c.is_active() for c in fx.values()]))
        if frames==215:
            report.append(dict(after_2s_active=[k for k,c in fx.items() if c.is_active()]))
            assert not report[0]["after_2s_active"]
            for c in fx.values():
                c.set_age_update_mode(u.NiagaraAgeUpdateMode.DESIRED_AGE)
        if frames<220: return
        if frames==220 or frames==until:
            run+=1
            if run==18:
                clear()
                console('fx.Niagara.DumpComponents')
                (root/'timings.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
                return
            if run>18: return
            until=frames+276
            samples.clear()
            i=indices[run//2]
            place()
            capture_actor.set_actor_location_and_rotation(camera.get_actor_location(),camera.get_actor_rotation(),False,True)
            if run%2==0:
                clear()
            thread.get_component_by_class(u.StaticMeshComponent).set_visibility(i==8 and run%2==1)
            return
        if run==18:
            if frames>until+55: close()
            return
        left=until-frames
        if left==241:
            console('csvprofile frames=180')
        if 40<=left<240:
            samples.append(delta)
        if left==39:
            assert len(samples)==200
            record=dict(run=run//6+1,key=shots[i][0],enabled=bool(run%2),samples=len(samples),
                        mean_ms=round(statistics.mean(samples),3),p95_ms=round(sorted(samples)[189],3),
                        active=[k for k,c in fx.items() if c.is_active()],visible=[k for k,c in fx.items() if c.is_visible()])
            if run<6:
                u.RenderingLibrary.export_render_target(world,texture,str(root/"Saved"),f"capture{run}.hdr")
            assert record["active"]==record["visible"]==([shots[i][0]] if run%2 else []),record
            report.append(record)
            u.log('VFX02 bench '+str(record))
    except Exception:
        u.log_error(traceback.format_exc())
        close()

u.EditorPythonScripting.set_keep_python_script_alive(True)
handle=u.register_slate_post_tick_callback(tick)
