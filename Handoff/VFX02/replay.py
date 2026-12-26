"""Render-capable editor fixture. Drive real components with synthetic event times."""
from pathlib import Path
import unreal as u
base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
# Execute the shared transient stage in this editor script's namespace so finish() can release references.
exec(compile((base/'scene.py').read_text(encoding='utf8'),str(base/'scene.py'),'exec'))
queue=[]
for fps in (30,60):
    for cycle in range(3):
        queue.extend((fps,cycle,t,kind,slot) for t,kind,slot in [
            (0.,'cast',15),(.18,'pull',8),(.283125,'arrive',4),(.663125,'hit',10),
            (.693125,'duplicate',None),(.8,'reset',11),(.83,'stale',None)])
    queue.extend((fps,3,t,kind,slot) for t,kind,slot in [
        (0.,'cast',15),(.18,'pull',8),(.235,'interrupt',9),(.283125,'stale',None),
        (.5,'miss',7),(.6,'reset',11)])
records=[]
ticks=0
step=-1
last_cycle=None
paths={k:c.get_path_name() for k,c in fx.items()}
def tick(dt):
    global ticks,i,step,last_cycle
    try:
        ticks+=1
        if ticks<130 or ticks%3: return
        if records:
            prev=records[-1]
            active=[k for k,v in fx.items() if v.is_active()]
            visible=[k for k,v in fx.items() if v.is_visible()]
            assert active==visible==prev['expected'],(prev,active,visible)
            assert thread.is_temporarily_hidden_in_editor()==('Pull' not in active)
            assert paths=={k:c.get_path_name() for k,c in fx.items()}
            prev['active']=active
        if not queue:
            assert not active and len(records)==54
            (root/'replay.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
            u.log('VFX02 replay passed: 54 samples, 3 reused components, zero active after cleanup')
            finish()
            return
        fps,cycle,t,kind,slot=queue[0]
        if last_cycle!=(fps,cycle):
            step=-1
            last_cycle=(fps,cycle)
        step+=1
        if step<math.ceil(fps*t): return
        queue.pop(0)
        if slot is not None:
            i=slot
            place()
        # Rejected callbacks are not sent to the components.
        expected={'cast':['Qi'],'pull':['Pull'],'hit':['Impact'],'duplicate':['Impact']}.get(kind,[])
        records.append(dict(fps=fps,cycle=cycle,time=t,first_step=step,event=kind,expected=expected))
    except Exception:
        u.log_error(traceback.format_exc())
        finish()
u.EditorPythonScripting.set_keep_python_script_alive(True)
handle=u.register_slate_post_tick_callback(tick)
