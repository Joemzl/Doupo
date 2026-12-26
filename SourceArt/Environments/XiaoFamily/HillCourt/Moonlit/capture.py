"""Reload the authored map. All test actors are transient and never saved."""
import unreal as u,json,traceback,time,math
from pathlib import Path
studio=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert studio==Path(__file__).resolve().parents[5]/'Saved'/'Studio'
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
A=u.EditorAssetLibrary
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
lib=u.SystemLibrary
assert level.load_level(dst+'/L_Moonlit')
world=editor.get_editor_world()
shots=studio/'Shots';shots.mkdir(exist_ok=True)
info=[]
for a in actors.get_all_level_actors():
    d={'class':a.get_class().get_name(),'name':a.get_actor_label()}
    if isinstance(a,u.StaticMeshActor):
        c=a.static_mesh_component
        d.update(mesh=c.static_mesh.get_name(),collision=str(c.get_collision_enabled()),mat=c.get_material(0).get_name())
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    info.append(d)
assert sum('mesh' in a for a in info)==8
assert not any(a.get('mesh')=='SM_TrainingTarget' or 'PlayerStart' in a['class'] for a in info)
manifest=json.loads((studio/'Input'/'meshes.json').read_text())
for name,v in manifest.items():
    mesh=A.load_asset(dst+'/'+name)
    box=mesh.get_bounding_box()
    v.update(triUE=mesh.get_num_triangles(0),cm=[box.min.to_tuple(),box.max.to_tuple()],material=mesh.get_material(0).get_name(),simple=u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_simple_collision_count(mesh))
    assert v['simple']==0 and v['triUE']==v['triangles'],name
    assert v['material']=='M_'+v['surface']
    assert all(abs(x*100-y)<.1 for a,b in zip(v['bounds'],v['cm']) for x,y in zip(a,b)),name
(shots/'audit.json').write_text(json.dumps(dict(actors=info,meshes=manifest,engine=lib.get_engine_version()),indent=2))
for cmd in ['r.VSync 0','t.MaxFPS 0','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.AntiAliasingMethod 2']:
    lib.execute_console_command(world,cmd)
cam=actors.spawn_actor_from_class(u.CameraActor,u.Vector(45,815.742,286.123))
cam.camera_component.set_field_of_view(68)
cam.camera_component.set_editor_property('constrain_aspect_ratio',False)
post=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,-200,0))
post.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
post.static_mesh_component.set_static_mesh(A.load_asset(dst+'/SM_TrainingTarget'))
views=[('Spawn',(45,815.742,286.123),-14,-90,-200),('Clear',(45,815.742,286.123),-14,-90,-200),('Pull',(45,815.742,286.123),-14,-90,130),('Detail',(91,46,126),-9,-110,-200),('Vista',(128,237,174),-3,-78,-200),('East',(0,0,214),-3,-38,-200),('West',(0,0,214),-3,-153,-200),('Reverse',(-48,-669,260),-13,90,-200)]
views.append(('Rush',(45,765.742,286.123),-14,-90,130))
for tag,py,ty in [('LockSpawn',350,-200),('LockPull',350,130),('LockRush',300,130)]:
    pos=(45,py+580*math.cos(math.radians(14)),170+580*math.sin(math.radians(14)))
    delta=pos[1]-ty
    views.append((tag,pos,math.degrees(math.atan2(100-pos[2],math.hypot(45,delta))),-90-math.degrees(math.atan2(45,delta)),ty))
(shots/'views.json').write_text(json.dumps(views,indent=2))
u.EditorPythonScripting.set_keep_python_script_alive(True)
(studio/'api.txt').write_text(u.AutomationLibrary.take_high_res_screenshot.__doc__)
tick=0
task=None
pending=None
def update(delta):
    global tick,task,pending,started
    try:
        tick+=1
        if pending:
            if tick>1800:raise RuntimeError(pending)
            if not pending.exists() or pending.stat().st_mtime<started or pending.stat().st_size==0:return
            pending=None
            tick=0
        if tick<60:return
        if not views:
            u.unregister_slate_post_tick_callback(handle)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            return
        name,pos,pitch,yaw,ty=views.pop(0)
        post.set_actor_location(u.Vector(0,ty,-400 if name=='Clear' else 0),False,True)
        cam.set_actor_location_and_rotation(u.Vector(*pos),u.Rotator(0,pitch,yaw),False,True)
        started=time.time()-.1
        pending=shots/(name+'.png')
        task=u.AutomationLibrary.take_high_res_screenshot(1920,1080,str(shots/(name+'.png')),mask_enabled=False,capture_hdr=False,camera=cam,delay=.5)
        tick=0
    except Exception:
        (studio/"trace.txt").write_text(traceback.format_exc())
        u.log_error(traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle)
        u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(update)

