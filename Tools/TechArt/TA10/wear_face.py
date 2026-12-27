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
    assert bench in ("","Reference","Baked","Mip","MipFull")
    night=os.getenv('TA10_NIGHT')=='1'
    folder = root.parent/("Bench"+bench) if bench else root.parent/("FaceP1b" if inspect=="FaceP1" else inspect or ("Tilt" if neck else "Face"))
    if night:folder=root.parent/('Moon08'+bench)
    # Isolate new captures from the old mismatched evidence.
    if bench:folder=folder.with_name(folder.name+"Sync")
    shade=os.getenv("TA10_BODY04")=="1"
    if shade:folder=root.parent/("Chin04"+bench)
    look=os.getenv("TA10_LOOK")
    if look:folder=root.parent/("Look04"+look)
    zone=os.getenv("TA10_LEVEL")
    jaw=os.getenv("TA10_JAW")=="1"
    if zone:folder=root.parent/("Bake03Jaw" if jaw else "Bake03UE08")/("Mip"+zone)
    if os.getenv("TA10_NECK")=="1":folder=root.parent/"Neck03"
    surface=os.getenv("TA10_REVIEW")
    if surface:
        assert not any((zone,look,shade,night,jaw,os.getenv("TA10_NECK")))
        assert surface.isascii() and surface.isalnum()
        folder=root.parent/("Surface05" if surface.startswith("Probe") else "Bake05UE08")/surface
    folder.mkdir(exist_ok=True,parents=True)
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
    if bench in ("Baked","Mip","MipFull"):asset=B.replace("FitB_v01","FitB_v03")+"SK_QY_Zone02Study"
    if shade and bench=="Reference":asset=B.replace("FitB_v01","FitB_v03")+"SK_QY_Body04Study"
    if os.getenv("TA10_CHIN")=="1":
        assert asset.endswith("SK_QY_Body04Study")
        asset=asset.replace("Body04Study","ChinStudy")
        folder=root.parent/"Chin04Normals"
        folder.mkdir(exist_ok=True)
    if zone:asset=B.replace("FitB_v01","FitB_v03")+"SK_QY_Zone03Study"
    if jaw:asset=asset.replace("Zone03Study","Zone03Jaw")
    if surface:
        sm=runpy.run_path(str(Path(__file__).with_name("surface05.py")))
        asset=sm["trial"]+("SK_QY_Surface05" if surface.startswith("Probe") else "SK_QY_Bake05")
    mesh=load(asset)
    if zone:runpy.run_path(str(Path(__file__).with_name("wear_level.py")))["select"](mesh)
    assert mesh and len(mesh.get_all_morph_target_names())==39
    if look=="Test":runpy.run_path(str(Path(__file__).with_name("wear_response.py")))["apply"](mesh,False)
    comp.set_skeletal_mesh_asset(mesh)
    if surface:
        assert mesh.get_path_name().split(".")[0]==asset
        assert [str(m.get_editor_property("material_slot_name")) for m in mesh.materials]==["Slot_Head","Slot_Cloth","Slot_Detail"]
        if surface.startswith("Probe"):sm["probe"](comp,surface)
        else:sm["apply"](comp,surface)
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
                         "arm":((0,0,0),(0,0,1),38),"Rear":((0,0,0),(0,0,1),54),"Front":((0,0,0),(0,0,1),54),
                         "player":((85,815.742,286.123),(85,350,170),55)}[view]
        h = comp.get_socket_location("head")
        ang = math.radians(angle)
        point = (-140*math.sin(ang)+h.x,h.y-140*math.cos(ang),h.z+11)
        aim = (h.x,h.y,h.z+4)
        fov = 21
        if view=="arm":
            aim=(h.x+8,h.y,h.z-29)
            fov=38
        if view in ("Rear","Front"):
            sign=1 if view=="Rear" else -1
            point=(85*sign,350+465.742*sign,286.123)
            aim=(85*sign,350,170)
            fov=53.668
        cam.set_actor_location_and_rotation(v(*point),u.MathLibrary.find_look_at_rotation(v(*point),v(*aim)),False,True)
        cap.set_editor_property("fov_angle",fov)
        token = channel
        cap.set_editor_property("capture_source",getattr(u.SceneCaptureSource,token))
        if bench:
            # Flush a changed mesh/material/channel before recording. Repeat the pose
            # at the very same animation time, without advancing the game clock.
            import hashlib,re
            cap.set_editor_property("camera_cut_this_frame",True)
            u.FitBPreview.capture(cap)
            repeated=u.FitBPreview.sample(comp,a,t,corrected,grip,blink)
            assert stats==repeated,(name,stats,repeated)
            weight=float(re.search(r" Blink=([0-9.]+)/",repeated)[1])
            assert abs(weight-blink)<1e-6 and abs(comp.get_morph_target("Blink")-blink)<1e-6
            u.FitBPreview.capture(cap)
        for _ in range(2):
            u.FitBPreview.capture(cap)
        rl.export_render_target(world,rt,str(folder),name+".png")
        finish(folder/(name+".png"))
        rows.append(dict(name=name,clip=path,phase=t,grip=grip,blink=blink,corrected=corrected,stats=stats))
        if bench:
            rows[-1].update(channel=channel,view=view,angle=angle,readback=weight,sha256=hashlib.sha256((folder/(name+".png")).read_bytes()).hexdigest())
        if surface:
            if not surface.startswith("Probe"):
                assert all(comp.get_material(i) for i in range(3))
                assert not any("DefaultMaterial" in comp.get_material(i).get_path_name() for i in range(3))
            rows[-1].update(subject=asset,review=surface,camera=list(point),aim=list(aim),fov=fov,
                            materials=[comp.get_material(i).get_path_name() for i in range(3)])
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
    if surface and surface.startswith("Probe"):
        angle=-38
        for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
            shot("Down2_"+suffix,"NeckProbe",.75,True,channel=channel)
        angle=0
        shot("Open0_lit","Idle",0.,True)
        shot("Up0_lit","NeckProbe",.25,True)
    elif bench in ("Mip","MipFull"):
        edit=u.MaterialEditingLibrary
        report={}
        vdir=B.replace("FitB_v01","FitB_v03")
        # Change only this process's nodes. No save, no texture changes.
        for level in (None,0,2,3,4):
            tag="Auto" if level is None else "Mip"+str(level)
            if level is not None:
                for label in ("Portrait","Arms"):
                    mat=load(vdir+"M_QY_Bake02_"+label)
                    for key in ("BASE_COLOR","NORMAL","ROUGHNESS"):
                        node=edit.get_material_property_input_node(mat,getattr(u.MaterialProperty,"MP_"+key))
                        assert isinstance(node,u.MaterialExpressionTextureSample),key
                        node.set_editor_property("mip_value_mode",u.TextureMipValueMode.TMVM_MIP_LEVEL)
                        node.set_editor_property("const_mip_value",level)
                        assert node.get_editor_property("const_mip_value")==level
                    edit.recompile_material(mat)
            for j,angle in enumerate((0,38,-38)):
                for pose,clip,t,blink in (("Open","Idle",0.,0.),("Half","Idle",0.,.5),("Closed","Idle",0.,1.),("Reopen","Idle",0.,0.),("Up","NeckProbe",.25,0.),("Arm","DodgeRight",.13/.28,0.)):
                    for src,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base")):
                        shot(f"{tag}_{pose}{j}_{suffix}",clip,t,True,blink=blink,view="arm" if pose=="Arm" else "front",channel=src)
            for side in ("Rear","Front"):
                shot(tag+"_"+side,"Idle",0,True,view=side)
            if level is None:
                for label in ("Portrait","Arms"):
                    for kind in ("BaseColor","Normal","ORM"):
                        tex=load(vdir+"T_QY_"+label+"_"+kind)
                        report[tex.get_name()]=dict(size=str(tex.blueprint_get_built_texture_size()),memory=tex.blueprint_get_memory_size())
                u.SystemLibrary.execute_console_command(world,"ListTextures")
        (folder/"textures.json").write_text(json.dumps(report,indent=2,default=str))
    elif bench:
        # Old and baked inputs share light, transforms, controller and lens.
        for j,angle in enumerate((0,38,-38)):
            for prefix,clip,phase,blink in (("Open","Idle",0.,0.),("Half","Idle",0.,.5),("Closed","Idle",0.,1.),("Reopen","Idle",0.,0.),
                      ("Up","NeckProbe",.25,0.),("Down","NeckProbe",.75,0.),("Arm","DodgeRight",.13/.28,0.)):
                for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
                    shot(f"{prefix}{j}_{suffix}",clip,phase,True,blink=blink,view="arm" if prefix=="Arm" else "front",channel=channel)
    if surface and not surface.startswith("Probe"):
        for angle,tag in ((180,"RearHead"),(145,"HairSide"),(0,"Wrist")):
            for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base")):
                shot(tag+"_"+suffix,"Idle",.516667,True,grip=.12,view="arm" if tag=="Wrist" else "front",channel=channel)
        u.SystemLibrary.execute_console_command(world,"ListTextures")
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
    if shade:
        angle=-38
        for shadow in (False,True):
            comp.set_cast_shadow(shadow)
            for ch,sfx in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_NORMAL","normal")):
                shot("Down2_shadow"+str(int(shadow))+"_"+sfx,"NeckProbe",.75,True,channel=ch)
    if os.getenv("TA10_NECK")=="1":
        angle=-38
        edit=u.MaterialEditingLibrary
        edit_mats=[]
        for slot in mesh.materials:
            mat=slot.get_editor_property("material_interface")
            if "M_QY_Bake03_" not in mat.get_name():continue
            edit_mats.append(mat)
        assert len(edit_mats)==2
        for variant in ("Flat","Sides"):
            for mat in edit_mats:
                if variant=="Flat":
                    node=edit.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-440,1680)
                    node.set_editor_property("constant",u.LinearColor(0.,0.,1.,1.))
                    assert edit.connect_material_property(node,"",u.MaterialProperty.MP_NORMAL)
                else:
                    node=edit.create_material_expression(mat,u.MaterialExpressionCustom,-480,1830)
                    sign=edit.create_material_expression(mat,u.MaterialExpressionTwoSidedSign,-850,1930)
                    inp=u.CustomInput()
                    inp.set_editor_property("input_name","Direction")
                    node.set_editor_property("inputs",[inp])
                    node.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
                    node.set_editor_property("code","return Direction>0?float3(0.65,0,0):float3(0,0.65,0);")
                    assert edit.connect_material_expressions(sign,"",node,"Direction")
                    assert edit.connect_material_property(node,"",u.MaterialProperty.MP_BASE_COLOR)
                edit.recompile_material(mat)
            for token,suffix in (("SCS_BASE_COLOR","base"),("SCS_FINAL_COLOR_LDR","lit"),("SCS_NORMAL","normal")):
                shot("Down2_"+variant+"_"+suffix,"NeckProbe",.75,True,channel=token)
    if night and bench=="Baked":
        angle=-38
        edit=u.MaterialEditingLibrary
        mat=load(B.replace("FitB_v01","FitB_v03")+"M_QY_Bake02_Portrait")
        props=(u.MaterialProperty.MP_NORMAL,u.MaterialProperty.MP_AMBIENT_OCCLUSION)
        normal,ao=[edit.get_material_property_input_node(mat,k) for k in props]
        flat=edit.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-840,600)
        flat.set_editor_property("constant",u.LinearColor(0.,0.,1.,1.))
        white=edit.create_material_expression(mat,u.MaterialExpressionConstant,-840,820)
        white.set_editor_property("r",1.)
        for label,n,a in (("NoAO",normal,white),("Flat",flat,ao),("FlatNoAO",flat,white),("Restored",normal,ao)):
            assert edit.connect_material_property(n,"",props[0])
            assert edit.connect_material_property(a,"R" if a==ao else "",props[1])
            edit.recompile_material(mat)
            for channel,suffix in (("SCS_FINAL_COLOR_LDR","lit"),("SCS_BASE_COLOR","base"),("SCS_NORMAL","normal")):
                shot(f"Down2_{label}_{suffix}","NeckProbe",.75,True,channel=channel)
    (folder/"face.json").write_text(json.dumps(rows,indent=2))
    cap.set_editor_property("texture_target",None)
    actors.destroy_actor(cam)
    actors.destroy_actor(actor)
    rl.release_render_target2d(rt)
    del comp,cam,cap,actor,rt,world,actors
    u.log("WEAR IMAGES PASS")

if os.getenv("TA10_BENCH")=="Bake05":
    import runpy
    os.environ["TA10_BENCH"]="Reference"
    for mode in os.environ["TA10_VIEWS"].split(","):
        os.environ["TA10_REVIEW"]=mode
        capture_review(False)
        runpy.run_path(str(Path(__file__).with_name("wear_player.py")))
elif os.getenv("TA10_BENCH")=="Probe05":
    os.environ["TA10_BENCH"]="Reference"
    for mode in ("ProbeOff","ProbeBack","ProbeBoth"):
        os.environ["TA10_REVIEW"]=mode
        capture_review(False)
elif os.getenv("TA10_BENCH")=="Neck":
    os.environ.update(TA10_BENCH="Baked",TA10_JAW="1",TA10_LEVEL="0",TA10_NECK="1")
    capture_review(False)
elif os.getenv("TA10_BENCH")=="Jaw":
    import runpy
    os.environ["TA10_BENCH"]="Baked"
    os.environ["TA10_JAW"]="1"
    for level in ("0","3","4"):
        os.environ["TA10_LEVEL"]=level
        capture_review(False)
    os.environ["TA10_LEVEL"]="0"
    os.environ["TA10_TAIL"]="1"
    runpy.run_path(str(Path(__file__).with_name("wear_player.py")))
elif os.getenv("TA10_BENCH")=="Zone03":
    import runpy
    os.environ["TA10_BENCH"]="Baked"
    for level in ("Auto","0","3","4"):
        os.environ["TA10_LEVEL"]=level
        capture_review(False)
        runpy.run_path(str(Path(__file__).with_name("wear_player.py")))
elif os.getenv("TA10_BENCH")=="Look":
    import runpy
    os.environ["TA10_BODY04"]="1"
    os.environ["TA10_BENCH"]="Reference"
    for look in ("Original","Test","Sign"):
        os.environ["TA10_LOOK"]=look
        if look!="Sign":capture_review(False)
        runpy.run_path(str(Path(__file__).with_name("wear_player.py")))
elif os.getenv("TA10_BENCH")=="Shade":
    for mode in ("Reference","Baked"):
        os.environ["TA10_BENCH"]=mode
        capture_review(False)
elif os.getenv("TA10_BENCH")=="Night":
    import runpy
    os.environ["TA10_NIGHT"]="1"
    for mode in ("Reference","Baked"):
        os.environ["TA10_BENCH"]=mode
        capture_review(False)
        runpy.run_path(str(Path(__file__).with_name("wear_player.py")))
else:
    capture_review(os.environ.get("TA10_TILT")=="1")
