from pathlib import Path
import unreal as u
base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
# Execute the shared transient stage in this editor script's namespace so finish() can release references.
exec(compile((base/'scene.py').read_text(encoding='utf8'),str(base/'scene.py'),'exec'))
def tick(dt):
    global i,task,ticks
    try:
        ticks+=1
        if time.monotonic()-start>240:
            raise TimeoutError()
        if ticks==220 and i==0: place()
        if task:
            if not task.is_task_done():
                return
            u.log('VFX02 shot '+str(shots[i]))
            i+=1
            if i==len(shots):
                finish()
                return
            ticks,task=0,None
            place()
        elif ticks>(270 if not i else 24):
            visible=[k for k,c in fx.items() if c.is_visible()]
            key=shots[i][0]
            assert [k for k,c in fx.items() if c.is_active()]==visible
            assert visible==([key] if key in fx else [])
            assert th.is_visible()==(key=='Pull')
            assert gcpt.is_visible()==(key=='Impact')
            if visible:
                assert fx[key].is_active()
            path=out/f'{i+1:02}_{shots[i][0]}_{shots[i][3]}.png'
            task=u.AutomationLibrary.take_high_res_screenshot(1280,720,str(path),camera=camera,delay=.15)
    except Exception:
        u.log_error(traceback.format_exc())
        finish()

i,ticks,task,start=0,0,None,time.monotonic()
u.EditorPythonScripting.set_keep_python_script_alive(True)
handle=u.register_slate_post_tick_callback(tick)
