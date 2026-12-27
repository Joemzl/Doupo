"""Render real skinned FitB samples in the frozen UE03 level, in a throwaway editor process."""
from pathlib import Path
import unreal as u
import json

def capture_review():
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root==Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear/QYTest"
    folder = root.parent/"Final"
    folder.mkdir(exist_ok=True)
    A = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01/"
    B = A.replace("FitA_v01","FitB_v01")
    load = u.EditorAssetLibrary.load_asset
    world = u.EditorLoadingAndSavingUtils.load_map("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit")
    assert world
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    v = u.Vector
    actor = actors.spawn_actor_from_class(u.SkeletalMeshActor,v(0,350,0),u.Rotator(yaw=-90),transient=True)
    comp = actor.get_component_by_class(u.SkeletalMeshComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    comp.set_skeletal_mesh_asset(load(B+"SK_QY_FitB"))
    cam = actors.spawn_actor_from_class(u.SceneCapture2D,v(85,815.742,286.123),u.Rotator(yaw=-90,pitch=-14),transient=True)
    cap = cam.get_component_by_class(u.SceneCaptureComponent2D)
    cap.set_editor_property("capture_every_frame",False)
    cap.set_editor_property("capture_on_movement",False)
    cap.set_editor_property("always_persist_rendering_state",True)
    rl = u.RenderingLibrary
    rt = rl.create_render_target2d(world,768,768,u.TextureRenderTargetFormat.RTF_RGBA8)
    cap.set_editor_property("texture_target",rt)
    rows = []

    def shot(name,clip,t,corrected,grip=.58,blink=0.,view="front",channel="SCS_FINAL_COLOR_LDR"):
        path = (B if clip in ("Jump","DodgeBack","DodgeBackSettle","Run","RunStart") else A)+"A_QY_"+clip
        a = load(path)
        assert a,path
        stats = u.FitBPreview.sample(comp,a,t,corrected,grip,blink)
        if name=="Warm0":
            u.FitBPreview.capture(cap)
        assert stats!="INVALID"
        point,aim,fov = {"front":((164,162,125),(0,350,87),35),"rear":((75,570,115),(0,350,83),33),
                         "side":((-153,470,110),(-12,350,79),39),"tail":((-89,519,105),(-16,350,78),22),"head":((74,182,161),(0,350,147),21),
                         "player":((85,815.742,286.123),(85,350,170),55)}[view]
        cam.set_actor_location_and_rotation(v(*point),u.MathLibrary.find_look_at_rotation(v(*point),v(*aim)),False,True)
        cap.set_editor_property("fov_angle",fov)
        token = channel
        cap.set_editor_property("capture_source",getattr(u.SceneCaptureSource,token))
        for _ in range(2):
            u.FitBPreview.capture(cap)
        rl.export_render_target(world,rt,str(folder),name+".png")
        assert (folder/(name+".png")).is_file()
        rows.append(dict(name=name,clip=path,phase=t,grip=grip,blink=blink,corrected=corrected,stats=stats))
        u.log("PREVIEW SHOT "+name+" "+stats)
    # Warm the first dynamic skeletal render object and its morph buffers.
    for k in range(2):
        shot("Warm"+str(k),"Idle",0,True)
    for j,(label,clip,t) in enumerate([("13","Run",1/14.4),("62","RunBackStop",.15/.2),("63","RunBackStop",(.191666667)/.2),
                                      ("69","DodgeBack",(5/24)/.28),("75","DodgeBackSettle",(11/24-.28)/.2),
                                      ("Jump","Jump",.25/.55),("Right","DodgeRight",.13/.28)]):
        for corrected in (False,True):
            shot(label+("_on" if corrected else "_off"),clip,t,corrected,view="head" if label=="Right" else "front")
    for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
        shot("Tail_"+suffix,"Idle",0,True,view="tail",channel=channel)
    comp.set_cast_shadow(False)
    shot("Tail_NoSelf","Idle",0,True,view="tail")
    comp.set_cast_shadow(True)
    for i in (13,14,15,16,20):
        shot("Side"+str(i),"Run",((i/24+.1)%.6)/.6,True,view="side")
    for i in (33,34):
        shot("Step"+str(i),"Run",((i/120+.1)%.6)/.6,True,view="rear")
    for i in range(32):
        t = i/24
        k,pos = ("RunStart",t/.2) if t<.2 else ("Run",((t+.1)%.6)/.6) if t<1.1 else ("RunStop",(t-1.1)/.2)
        shot("Travel"+str(i).zfill(2),k,pos,True,view="side")
    shot("Blink","Idle",0,True,blink=1,view="head")
    shot("Open","Idle",0,True,blink=0,view="head")
    shot("Player","Idle",.2/3.6,True,view="player")
    for name,n in (("Jump",14),("DodgeBack",7),("DodgeBackSettle",5),("RunBackStop",5),("DodgeRight",7)):
        for i in range(n):
            duration = {"Jump":.55,"DodgeBack":.28,"DodgeBackSettle":.20,"RunBackStop":.20,"DodgeRight":.28}[name]
            t = (i/24+((7/24)-.28 if name=="DodgeBackSettle" else 0.))
            phase = t/duration
            shot(name+str(i).zfill(2),name,phase,True,grip=0 if name=="Jump" else .58)
    (folder/"weights.json").write_text(json.dumps(rows,indent=2))
    cap.set_editor_property("texture_target",None)
    actors.destroy_actor(cam)
    actors.destroy_actor(actor)
    rl.release_render_target2d(rt)
    del comp,cam,cap,actor,rt,world,actors

    u.log("WEAR IMAGES PASS")

capture_review()
