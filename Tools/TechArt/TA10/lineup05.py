"""UE technical turnarounds. Blank unsaved world, no changes to the playable map."""
import unreal as u
from pathlib import Path
from hashlib import sha256
import json,math,os,runpy
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
lab=Path(__file__).resolve().parents[3]/"Saved/TA10"
assert __debug__ and root==lab/"BWear/Wear/QYTest"
variant=os.environ["TA10_SET"]
assert variant in ("CL05","CL05P2")
manifest=lab/variant/(variant+".sha256")
def digest(p):return sha256(p.read_bytes()).hexdigest()
assert digest(manifest)=={"CL05":"17f3ef32838ab6b6d13f26b0b8ad08ea820faf35e19e94be11a9a49b667862bb","CL05P2":"22688c0feb500a8c120c747c437400cf2857658a00c5caee5875db4c0f0b710d"}[variant]
pins={k:h for h,k in (row.split() for row in manifest.read_text().splitlines())}
assert len(pins)==74
used={k:h for k,h in pins.items() if not Path(k).name.startswith("A_") or k.endswith("/A_QY_Idle.uasset")}
assert len(used)==12
for k,h in used.items():assert digest(root/k)==h,k
folder=lab/"Lineup05/Studio"/variant
folder.mkdir(parents=True,exist_ok=True)
assert not (folder/"capture.json").exists()
finish=runpy.run_path(str(Path(__file__).with_name("wear_png.py")))["finish"]
def shoot():
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    assert world
    v=u.Vector
    rot=u.Rotator
    made=[]
    def actor(kind,loc,ang=rot()):
        a=actors.spawn_actor_from_class(kind,v(*loc),ang,transient=True)
        made.append(a)
        return a
    lights=[(-37,64,2.10),(-14,137,1.12),(-26,-55,1.48),(-12,-140,1.20),(48,15,.44)]
    lights=[(p,y,k*4.) for p,y,k in lights]
    for pitch,yaw,power in lights:
        light=actor(u.DirectionalLight,(0,0,350),rot(pitch=pitch,yaw=yaw))
        c=light.get_component_by_class(u.DirectionalLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_intensity(power)
        c.set_cast_shadows(False)
    load=u.EditorAssetLibrary.load_asset
    cube=load("/Engine/BasicShapes/Cube")
    for i in range(4):
        wall=actor(u.StaticMeshActor,((1 if i==0 else -1)*670 if i<2 else 0,0 if i<2 else (1 if i==2 else -1)*670,94))
        c=wall.get_component_by_class(u.StaticMeshComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_static_mesh(cube)
        c.set_cast_shadow(False)
        wall.set_actor_scale3d(v(.1,14,11) if i<2 else v(14,.1,11))
    path="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/"
    mesh=load(path+"SK_XiaoYan_Teen_QingYi")
    idle=load(path+"A_QY_Idle")
    assert mesh and idle and len(mesh.get_all_morph_target_names())==39
    body=actor(u.SkeletalMeshActor,(0,0,0),rot(yaw=-90))
    comp=body.get_component_by_class(u.SkeletalMeshComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    comp.set_skeletal_mesh_asset(mesh)
    mats=[comp.get_material(i).get_path_name().split(".")[0] for i in range(3)]
    assert mats==[path+"M_QY_05_"+n for n in ("Head","Cloth","Detail")]
    cam=actor(u.SceneCapture2D,(0,-300,95))
    cap=cam.get_component_by_class(u.SceneCaptureComponent2D)
    for key,value in (("capture_every_frame",False),("capture_on_movement",False),("always_persist_rendering_state",True),("capture_source",u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)):
        cap.set_editor_property(key,value)
    post=cap.get_editor_property("post_process_settings")
    for name,value in (("auto_exposure_method",u.AutoExposureMethod.AEM_MANUAL),("auto_exposure_apply_physical_camera_exposure",False),("auto_exposure_bias",0.),("vignette_intensity",0.),("bloom_intensity",0.)):
        post.set_editor_property("override_"+name,True)
        post.set_editor_property(name,value)
    cap.set_editor_property("post_process_settings",post)
    rl=u.RenderingLibrary
    rt=rl.create_render_target2d(world,1024,1024,u.TextureRenderTargetFormat.RTF_RGBA8)
    cap.set_editor_property("texture_target",rt)
    rows=[]
    def shot(tag,angle,full=False,blink=0.,grip=.12):
        def pose():
            info=u.FitBPreview.sample(comp,idle,0.,True,grip,blink)
            assert info!="INVALID" and f" Blink={blink:.6f}/" in info
            assert abs(comp.get_morph_target("Blink")-blink)<1e-5
            return info
        info=pose()
        h=comp.get_socket_location("head")
        aim=(0.,0.,87.) if full else (h.x,h.y,h.z+4.)
        radius=350. if full else 140.
        theta=math.radians(angle)
        point=(aim[0]-radius*math.sin(theta),aim[1]-radius*math.cos(theta),aim[2]+(0 if full else 7.))
        fov=32. if full else 21.
        cam.set_actor_location_and_rotation(v(*point),u.MathLibrary.find_look_at_rotation(v(*point),v(*aim)),False,True)
        cap.set_editor_property("fov_angle",fov)
        cap.set_editor_property("camera_cut_this_frame",True)
        u.FitBPreview.capture(cap)
        assert pose()==info
        for _ in range(4):u.FitBPreview.capture(cap)
        out=folder/(tag+".png")
        rl.export_render_target(world,rt,str(folder),out.name)
        finish(out)
        rows.append(dict(file=out.name,angle=angle,position=point,aim=aim,fov=fov,blink=blink,grip=grip,hash=digest(out),stats=info))
    for angle,tag in ((0,"Front"),(38,"P38"),(-38,"N38"),(90,"P90"),(-90,"N90"),(180,"Rear")):
        shot("Head_"+tag,angle)
        shot("Body_"+tag,angle,True)
        if abs(angle)<=38:
            for n,w in (("Half",.5),("Closed",1.),("Reopen",0.)):shot(n+"_"+tag,angle,blink=w)
    for w,tag in ((0.,"Open"),(.5,"Half"),(1.,"Fist")):shot("Grip_"+tag,0,True,grip=w)
    assert len(rows)==24
    cap.set_editor_property("texture_target",None)
    rl.release_render_target2d(rt)
    for obj in reversed(made):actors.destroy_actor(obj)
    (folder/"capture.json").write_text(json.dumps(dict(variant=variant,packages=used,manifest=digest(manifest),lights=lights,mesh=mesh.get_path_name(),clip=idle.get_path_name(),time_s=0,materials=mats,shots=rows),indent=2))
    u.log("LINEUP PASS "+variant)
shoot()
