"""Render real skinned FitB samples in the frozen UE03 level, in a throwaway editor process."""
from pathlib import Path
import unreal as u
import json

import os

def capture_review(neck):
    import runpy
    finish=runpy.run_path(str(Path(__file__).with_name("wear_png.py")))["finish"]
    inspect = os.environ.get("TA10_SKIN","")
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root==Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear/QYTest"
    assert inspect in ("","SkinA","SkinB","SkinD","FaceP1")
    bench=os.getenv("TA10_BENCH","")
    assert bench in ("","Reference","Baked")
    folder = root.parent/("Bench"+bench) if bench else root.parent/("FaceP1b" if inspect=="FaceP1" else inspect or ("Tilt" if neck else "Face"))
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
    asset=B+"SK_QY_"+("SkinB" if inspect=="SkinB" else "FitB")
    if inspect=="SkinD":asset=B.replace("FitB_v01","FitB_v02")+"SK_QY_FitB02"
    if inspect=="FaceP1" or bench:asset=B.replace("FitB_v01","FitB_v03")+"SK_QY_FitB03b"
    if bench=="Reference":asset=B.replace("FitB_v01","FitB_v03")+"SK_QY_FitB03f"
    if bench=="Baked":asset=B.replace("FitB_v01","FitB_v03")+"SK_QY_Zone02Study"
    mesh=load(asset)
    assert mesh and len(mesh.get_all_morph_target_names())==39
    comp.set_skeletal_mesh_asset(mesh)
    cam = actors.spawn_actor_from_class(u.SceneCapture2D,v(85,815.742,286.123),u.Rotator(yaw=-90,pitch=-14),transient=True)
    cap = cam.get_component_by_class(u.SceneCaptureComponent2D)
    cap.set_editor_property("capture_every_frame",False)
    cap.set_editor_property("capture_on_movement",False)
    cap.set_editor_property("always_persist_rendering_state",True)
    rl = u.RenderingLibrary
    rt = rl.create_render_target2d(world,768,768,u.TextureRenderTargetFormat.RTF_RGBA8)
    cap.set_editor_property("texture_target",rt)
    rows = []
    import math
    def shot(name,clip,t,corrected,grip=.58,blink=0.,view="front",channel="SCS_FINAL_COLOR_LDR"):
        path = (B if clip in ("NeckProbe","Jump","DodgeBack","DodgeBackSettle","Run","RunStart") else A)+"A_QY_"+clip
        a = load(path)
        assert a,path
        stats = u.FitBPreview.sample(comp,a,t,corrected,grip,blink)
        if name=="Warm0":
            u.FitBPreview.capture(cap)
        assert stats!="INVALID"
        point,aim,fov = {"front":((164,162,125),(0,350,87),35),"rear":((75,570,115),(0,350,83),33),
                         "side":((-153,470,110),(-12,350,79),39),"tail":((-89,519,105),(-16,350,78),22),"head":((74,182,161),(0,350,147),21),
                         "arm":((0,0,0),(0,0,1),38),
                         "player":((85,815.742,286.123),(85,350,170),55)}[view]
        h = comp.get_socket_location("head")
        ang = math.radians(angle)
        point = (-140*math.sin(ang)+h.x,h.y-140*math.cos(ang),h.z+11)
        aim = (h.x,h.y,h.z+4)
        fov = 21
        if view=="arm":
            aim=(h.x+8,h.y,h.z-29)
            fov=38
        cam.set_actor_location_and_rotation(v(*point),u.MathLibrary.find_look_at_rotation(v(*point),v(*aim)),False,True)
        cap.set_editor_property("fov_angle",fov)
        token = channel
        cap.set_editor_property("capture_source",getattr(u.SceneCaptureSource,token))
        for _ in range(2):
            u.FitBPreview.capture(cap)
        rl.export_render_target(world,rt,str(folder),name+".png")
        finish(folder/(name+".png"))
        rows.append(dict(name=name,clip=path,phase=t,grip=grip,blink=blink,corrected=corrected,stats=stats))
        u.log("PREVIEW SHOT "+name+" "+stats)

    def gaze(y,p):
        z,x=math.radians(y),math.radians(-p)
        sz,cz,sx,cx=math.sin(z),math.cos(z),math.sin(x),math.cos(x)
        for key,w in zip(("00","01","02","10","11","12","21","22"),
                         ((cz-1)/.04,-sz*cx/.26,sz*sx/.05,sz/.26,(cz*cx-1)/.06,-cz*sx/.18,sx/.18,(cx-1)/.02)):
            comp.set_morph_target("Look"+key,w)

    angle=0
    shot("Warm0","Idle",0,True)
    shot("Warm1","Idle",0,True)
    if bench:
        # Old and baked inputs share light, transforms, controller and lens.
        for j,angle in enumerate((0,38,-38)):
            for prefix,clip,phase,blink in (("Open","Idle",0.,0.),("Half","Idle",0.,.5),("Closed","Idle",0.,1.),
                      ("Up","NeckProbe",.25,0.),("Down","NeckProbe",.75,0.),("Arm","DodgeRight",.13/.28,0.)):
                for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
                    shot(f"{prefix}{j}_{suffix}",clip,phase,True,blink=blink,view="arm" if prefix=="Arm" else "front",channel=channel)
    for j,angle in enumerate(() if bench else (0,38,-38)):
        if inspect:
            gaze(0,0)
            for state in (0,.5,1):
                for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
                    shot(f"V{j}_{int(state*2)}_{suffix}","Idle",0,True,blink=state,channel=channel)
            continue
        if neck:
            for i in range(48):
                shot("N"+str(48*j+i).zfill(3),"NeckProbe",i/48,True)
            continue
        for i in range(36):
            blink = max(0,1-abs(i-6)/2)
            gaze(15*math.sin(max(0,(i-10))*math.pi/12),10*math.sin(max(0,(i-10))*math.pi/6))
            shot("E"+str(36*j+i).zfill(3),"Idle",i/(30*3.6),True,blink=blink)
        gaze(0,0)
        for clip,t in (("DodgeBack",.60),("Jump",.45),("DodgeRight",.47),("Punch3",.37)):
            shot(clip+str(j),clip,t,True)
    (folder/"face.json").write_text(json.dumps(rows,indent=2))
    cap.set_editor_property("texture_target",None)
    actors.destroy_actor(cam)
    actors.destroy_actor(actor)
    rl.release_render_target2d(rt)
    del comp,cam,cap,actor,rt,world,actors
    u.log("WEAR IMAGES PASS")

capture_review(os.environ.get("TA10_TILT")=="1")
