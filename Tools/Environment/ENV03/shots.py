"""Offscreen RHI only. Use ExecCmds py with a fresh process on the audited level."""
import unreal as u, json, math, traceback
from pathlib import Path
root=Path(__file__).resolve().parents[3]
stage=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert stage.parent==root/'Saved/ENV03' and (stage/'audit.json').exists()
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/'
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assert levels.load_level(dst+'L_Moonlit')
out=stage/'Shots'
out.mkdir(exist_ok=True)
dummy=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,-200,0))
dummy.static_mesh_component.set_static_mesh(u.EditorAssetLibrary.load_asset(dst+'SM_TrainingTarget'))
dummy.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
camera=actors.spawn_actor_from_class(u.CameraActor,u.Vector(0,0,0))
lens=camera.camera_component
lens.set_field_of_view(68.)
lens.set_aspect_ratio(16/9)
frames=[]
def view(name,y,eye,pitch,yaw):
    frames.append(dict(name=name,eye=eye,pitch=pitch,yaw=yaw,target_y=y))
def orbit(name,y,py,pitch,yaw,arm=480,lock=False,shoulder=45):
    theta=math.radians(pitch)
    a=math.radians(yaw)
    r=arm*math.cos(theta)
    eye=(-shoulder*math.sin(a)-r*math.cos(a),py+shoulder*math.cos(a)-r*math.sin(a),170-arm*math.sin(theta))
    if lock:
        angle=u.MathLibrary.find_look_at_rotation(u.Vector(*eye),u.Vector(0,y,100))
        pitch,yaw=angle.pitch,angle.yaw
    view(name,y,eye,pitch,yaw)
for lock in [False,True]:
    for name,py,y in [('A',350,-200),('B220',350,130),('B170',300,130)]:
        orbit(name+('_lock' if lock else ''),y,py,-14,-90,580 if lock else 480,lock)
view('Side',130,(275,130,95),-3,180)
view('Face',130,(38,387,97),-3,-98.4)
for az in range(0,360,30):
    orbit('Orbit%03d'%az,-200,0,-14,az-90)
orbit('Up',-200,350,14,-90)
orbit('Down',130,300,-62,-90)
for yaw in [-115,-90,-65]:
    orbit('Offset85_%d'%abs(yaw),130,300,-14,yaw,shoulder=85)
orbit('EdgeLow',-200,560,14,-90,580)
view('Plan',-200,(0,0,1800),-90,-90)
for step in range(-8,9):
    orbit('Seam%02d'%(step+8),-200,0,-14,90+step*.5)
for tag,arms,pivot in [('Wide',(480,580),170),('Short',(430,485),140)]:
    for lock in [False,True]:
        arm=arms[int(lock)]
        angle=math.radians(14)
        eye=(85,350+arm*math.cos(angle),pivot+arm*math.sin(angle))
        look=u.MathLibrary.find_look_at_rotation(u.Vector(*eye),u.Vector(0,-200,100))
        view(tag+('_lock' if lock else ''),-200,eye,look.pitch if lock else -14,look.yaw if lock else -90)
        frames[-1].update(hfov=84.,arm=arm,pivot=pivot,shoulder=85)
# PM-28. Additional CL-12 16:9 projection. Static camera probes only.
def proposed(name,px,py,az,pitch=-14,foot=0,y=-200,lock=False,arm=None):
    yaw=az-90
    if arm is None:arm=485 if lock else 430
    a=math.radians(yaw)
    r=arm*math.cos(math.radians(pitch))
    eye=(px-85*math.sin(a)-r*math.cos(a),py+85*math.cos(a)-r*math.sin(a),
         foot+140-arm*math.sin(math.radians(pitch)))
    if lock:
        look=u.MathLibrary.find_look_at_rotation(u.Vector(*eye),u.Vector(0,y,100))
        pitch,yaw=look.pitch,look.yaw
    view(name,y,eye,pitch,yaw)
    frames[-1].update(hfov=83.9331,arm=arm,pivot=140,shoulder=85,foot=[px,py,foot],az=az)

for lock in [False,True]:
    for tag,py,y in [('A',350,-200),('B220',350,130),('B170',300,130)]:
        proposed('Proposed'+tag+('_lock' if lock else ''),0,py,0,y=y,lock=lock)
for az in range(0,360,15):
    proposed('Turn%03d'%az,0,0,az)
for i,(lo,hi) in enumerate([(50,59.4),(110,125),(235,250),(300.6,310)]):
    for j in range(5):
        proposed('Join%d_%d'%(i,j),0,0,lo+(hi-lo)*j/4)
for x in [-250,250]:
    proposed('Strafe%d'%x,x,0,180)
proposed('JumpUp',0,350,0,14,90)
proposed('JumpDown',0,350,180,-62,90)
proposed('JumpRidge',35,-140,180,-14,90)

# Static conservative probe against the approved extruded hull (25 cm sphere, 15 cm setback).
request=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.request.json'
rocks=json.loads(json.loads(request.read_text(encoding='utf8'))['input']['layout'])['rock_proposals']
for rock,py in zip(rocks,[-105,-140,-38]):
    x=rock['center_xy'][0]
    poly=rock['outline_xy']
    def clearance(d):
        y=py-d*math.cos(math.radians(14))
        z=140-d*math.sin(math.radians(14))
        def edge(a,b):
            dx,dy=b[0]-a[0],b[1]-a[1]
            t=min(1,max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
            return math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)
        return math.hypot(min(edge(a,b) for a,b in zip(poly,poly[1:]+poly[:1])),max(z-rock['height'],0))
    hit=next(d*.1 for d in range(4301) if clearance(d*.1)<=25)
    assert clearance(hit-15)>25
    proposed('Rock'+rock['id'],x+85,py,180,14,arm=hit-15)
    frames[-1].update(hull_clearance=clearance(hit-15))
priority=['A','Short','Orbit090','Orbit180','Orbit270']
frames.sort(key=lambda row:priority.index(row['name']) if row['name'] in priority else len(priority))
assert len(frames)==106
selection=['A','Short','Face','Orbit180','ProposedB170','ProposedB220','ProposedA','ProposedA_lock',
           'ProposedB170_lock','ProposedB220_lock','B170','B220','A_lock','Side','Orbit090','Orbit270',
           'Plan','JumpDown','JumpUp','RockL','RockC','RockR','Turn300','Turn315','Turn330','EdgeLow','Offset85_65']
frames=sorted((r for r in frames if r['name'] in selection),key=lambda r:selection.index(r['name']))
assert len(frames)==len(selection)
view('Bark',-200,(-615,-419,183),6,-119)
view('Stone',-200,(122,-258,92),-9,-144)
view('Cord',130,(47,243,112),-4,-112.6)
if stage.name in ('Pass8B','Pass8C','Pass8D'):
    selected=['Cord','Face','Short','ProposedA','ProposedB220','ProposedB170','ProposedB170_lock',
              'ProposedB220_lock','A','Bark','Turn300','Orbit180','RockC','Plan','Side','JumpDown']
    frames=sorted([r for r in frames if r['name'] in selected],key=lambda r:selected.index(r['name']))
    assert len(frames)==len(selected)
(out/'eyes.json').write_text(json.dumps(frames,indent=2)+'\n',encoding='utf8')
counter=0
index=0
def tick(dt):
    global index,counter,task
    try:
        if index==len(frames):
            actors.destroy_actor(camera)
            actors.destroy_actor(dummy)
            u.unregister_slate_post_tick_callback(handle)
            u.log('ENV03 CAPTURE COMPLETE')
            u.SystemLibrary.quit_editor()
            return
        row=frames[index]
        if counter==0:
            lens.set_field_of_view(row.get("hfov",68.))
            camera.set_actor_location_and_rotation(u.Vector(*row['eye']),u.Rotator(0,row['pitch'],row['yaw']),False,True)
            dummy.set_actor_location(u.Vector(0,row['target_y'],0),False,True)
            levels.pilot_level_actor(camera)
        counter+=1
        ready=180 if not index else 32
        path=out/(row['name']+'.png')
        if counter==ready:
            u.log('ENV03 SHOT '+row['name'])
            task=None
            task=u.AutomationLibrary.take_high_res_screenshot(1920,1080,str(path),camera=camera,delay=0.)
        if counter>ready+8 and path.exists() and task is not None:
            index+=1
            counter=0
        if counter>ready+500:raise TimeoutError(str(path))
    except Exception:
        u.log_error(traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle)
        u.SystemLibrary.quit_editor()
handle=u.register_slate_post_tick_callback(tick)
