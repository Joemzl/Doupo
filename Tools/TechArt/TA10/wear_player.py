"""TA10 isolated UE08 material comparison at R584 Near60 frame 30."""
import unreal as u
from pathlib import Path
import math,os,json

def preview():
    root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root==Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear/QYTest"
    trial="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/"
    A=trial+"FitA_v01/"
    B=trial+"FitB_v02/"
    night=os.getenv("TA10_NIGHT")=="1"
    bench=os.getenv("TA10_BENCH","")
    folder=root.parent/("Moon08"+bench+"Sync" if night else "Player03")
    look=os.getenv("TA10_LOOK")
    if look:folder=root.parent/("Look04"+look)
    zone=os.getenv("TA10_LEVEL")
    if zone:folder=root.parent/"Bake03UE08"/("Mip"+zone)
    tail=os.getenv("TA10_TAIL")=="1"
    if tail:folder=root.parent/("Tail03Curve" if os.getenv("TA10_CURVE")=="1" else "Tail03Mask")
    folder.mkdir(exist_ok=True,parents=True)
    lib=u.EditorAssetLibrary
    load=lib.load_asset
    world=u.EditorLoadingAndSavingUtils.load_map("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit")
    from runpy import run_path
    finish=run_path(str(Path(__file__).with_name("wear_png.py")))["finish"]
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    v=u.Vector
    actor=actors.spawn_actor_from_class(u.SkeletalMeshActor,v(0,350,0),u.Rotator(yaw=-90),transient=True)
    comp=actor.get_component_by_class(u.SkeletalMeshComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    B=trial+"FitB_v03/"
    mesh=load(B+(("SK_QY_Zone02Study" if bench=="Baked" else "SK_QY_FitB03f") if night else "SK_QY_FitB03b"))
    if look:mesh=load(B+"SK_QY_Body04Study")
    if look=="Sign":run_path(str(Path(__file__).with_name("wear_response.py")))["apply"](mesh,True)
    if zone:
        mesh=load(B+"SK_QY_Zone03Study")
        run_path(str(Path(__file__).with_name("wear_level.py")))["select"](mesh)
    comp.set_skeletal_mesh_asset(mesh)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,v(85,767.227,244.026),u.Rotator(yaw=-90,pitch=-14),transient=True)
    cap=cam.get_component_by_class(u.SceneCaptureComponent2D)
    for k,value in (("capture_every_frame",False),("capture_on_movement",False),("always_persist_rendering_state",True)):
        cap.set_editor_property(k,value)
    rl=u.RenderingLibrary
    rt=rl.create_render_target2d(world,1280,720,u.TextureRenderTargetFormat.RTF_RGBA8)
    cap.set_editor_property("texture_target",rt)
    def shot(label,near=False,channel="SCS_FINAL_COLOR_LDR",shadow=True):
        comp.set_cast_shadow(shadow)
        point=v(85,767.227,244.026) if not near else v(22,582,128)
        if label.startswith("Front"):point=v(-22,118,128)
        ang=u.Rotator(yaw=-90,pitch=-14) if not near else u.MathLibrary.find_look_at_rotation(point,v(-6,350,101))
        cam.set_actor_location_and_rotation(point,ang,False,True)
        cap.set_editor_property("fov_angle",31. if near else 83.9329)
        cap.set_editor_property("capture_source",getattr(u.SceneCaptureSource,channel))
        for _ in range(4):u.FitBPreview.capture(cap)
        rl.export_render_target(world,rt,str(folder),label+".png")
        finish(folder/(label+".png"))
    a=load(A+"A_QY_Idle")
    def pose():
        assert u.FitBPreview.sample(comp,a,.516667/a.get_play_length(),True,.12,0.)!="INVALID"
    pose()
    shot("Warm")
    shot("Base")
    shot("Back",True)
    shot("Color",True,"SCS_BASE_COLOR")
    shot("Normal",True,"SCS_NORMAL")
    if zone or look:
        shot("Front",True)
        shot("FrontColor",True,"SCS_BASE_COLOR")
    if not night:shot("NoShadow",True,shadow=False)
    comp.set_cast_shadow(True)
    if not night and os.getenv("TA10_MATERIAL")=="1":
        from runpy import run_path
        make=run_path(str(Path(__file__).with_name("wear_rim.py")))["make"]
        for i,slot in enumerate(mesh.materials):
            label=str(slot.get_editor_property("material_slot_name")).removeprefix("Slot_")
            if label in ("Head","Cloth"):
                mat=make(A,B,label)
                comp.set_material(i,mat)
        pose()
        shot("RimWarm")
        shot("Rim")
        shot("RimBack",True)
    if tail:run_path(str(Path(__file__).with_name("wear_tail.py")))["sweep"](mesh,shot)
    cap.set_editor_property("texture_target",None)
    actors.destroy_actor(cam)
    actors.destroy_actor(actor)
    rl.release_render_target2d(rt)
    u.log("WEAR IMAGES PASS")

preview()
