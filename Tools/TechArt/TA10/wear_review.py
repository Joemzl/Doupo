"""Render real skinned FitB samples in a throwaway editor process."""
from pathlib import Path
import unreal as u
import json

import os

def capture_review():
    import runpy
    finish=runpy.run_path(str(Path(__file__).with_name("wear_png.py")))["finish"]
    third=os.getenv("TA10_PANTS")=="1"
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root==Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear/QYTest"
    C = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v02/"
    V=C.replace("FitB_v02","FitB_v03")
    rev=runpy.run_path(str(Path(__file__).with_name("wear_variant.py")))["revision"]()
    folder = root.parent/("Review03"+rev if third else "Review02")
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
    comp.set_skeletal_mesh_asset(load(V+"SK_QY_FitB03"+rev if third else C+"SK_QY_FitB02"))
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
        path = (V if clip.startswith("PassSide") else C if clip in ("Run","RunStop") else B if clip in ("TurnProbe","Jump","DodgeBack","DodgeBackSettle","RunStart","CircleR066","CircleR108") else A)+"A_QY_"+clip
        a = load(path)
        assert a,path
        stats = u.FitBPreview.sample(comp,a,t,corrected,grip,blink)
        if name=="Warm0":
            u.FitBPreview.capture(cap)
        assert stats!="INVALID"
        if view=="front":
            h = comp.get_socket_location("head")
            ang = math.radians(angle)
            point = (-140*math.sin(ang)+h.x,h.y-140*math.cos(ang),h.z+11)
            aim = (h.x,h.y,h.z+4)
            fov = 31 if abs(angle)>90 else 24
        else:
            point,aim,fov = {
                "right":((250,510,112),(0,350,84),24),
                "left":((-220,150,112),(0,350,84),24),
                "lock":((480,466,256),(0,350,82),16),
                "tail":((-105,530,101),(-12,350,78),25),
                "full":((149,68,117),(0,350,87),35)
            }[view]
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
    for j,angle in enumerate((0,38,-38,138,-138)):
        for i in range(48):
            blink = max(0,1-min(abs(i-12),abs(i-36))/2)
            gaze(15*math.sin(i*math.pi/24),10*math.sin(i*math.pi/12))
            shot(f"H{48*j+i:03}","TurnProbe",i/48,True,blink=blink)
    gaze(0,0)
    for j,view in enumerate(("full","right","left","tail")):
        for i in range(39):
            t = i/30
            clip,phase = ("RunStart",t/.2) if i<6 else ("Run",(t+.1)%.6/.6) if i<33 else ("RunStop",(t-1.1)/.2)
            shot(f"R{39*j+i:03}",clip,phase,True,view=view)
    for j,view in enumerate(("lock","tail","left")):
        for n in range(9):
            shot(f"D{j*9+n:03}","Dodge",n/30/.28,True,view=view)
        for n in range(15):
            t=n/30
            clip,phase=("DodgeBack",t/.28) if t<.28 else ("DodgeBackSettle",(t-.28)/.2)
            shot(f"B{j*15+n:03}",clip,phase,True,view=view)
        for n in range(15):
            shot(f"S{j*15+n:03}","CircleR066",n/15,True,view=view)
    for j,view in enumerate(("lock","tail","left","full")):
        for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
            shot(f"D69_{view}_{suffix}","DodgeBack",5/24/.28,True,view=view,channel=channel)
            shot(f"D678_{view}_{suffix}","Dodge",7/30/.28,True,view=view,channel=channel)
            shot(f"F74_{view}_{suffix}","Run",13/30/.6,True,view=view,channel=channel)
    if third:
        for j,view in enumerate(("tail","right","left","full")):
            for side in "LR":
                for i in range(12):
                    shot(f"P{j*24+12*int(side=='R')+i:03}","PassSide"+side,i/12,True,view=view)
    (folder/"review.json").write_text(json.dumps(rows,indent=2))
    cap.set_editor_property("texture_target",None)
    actors.destroy_actor(cam)
    actors.destroy_actor(actor)
    rl.release_render_target2d(rt)
    del comp,cam,cap,actor,rt,world,actors
    u.log("WEAR IMAGES PASS")

capture_review()
