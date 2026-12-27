"""Reconstruct the two locked Step30 player views without touching gameplay."""
from pathlib import Path
import hashlib, re, math, json, runpy
import unreal as u

def focus():
    root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    repo=Path(__file__).resolve().parents[3]
    assert root==repo/"Saved/TA10/BWear/Wear/QYTest"
    finish=runpy.run_path(str(Path(__file__).with_name("wear_png.py")))["finish"]
    log=(repo.parent/"CL-12/Saved/CL12/Wear05/Step30.log").read_bytes()
    assert hashlib.sha256(log).hexdigest()=="96310fa0093ac0f0ba4ce9ae2f8f429f43d8affdb5411f7fab0346e9ac2ef754"
    source=log.decode("utf8",errors="replace")
    import os
    body=os.getenv("TA10_BODY04")=="1"
    dest=root.parent/("FocusBody04" if body else "Focus05")
    dest.mkdir(exist_ok=True)
    base="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/"
    world=u.EditorLoadingAndSavingUtils.load_map("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit")
    assert world
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    v=u.Vector
    actor=actors.spawn_actor_from_class(u.SkeletalMeshActor,v(0,350,0),u.Rotator(yaw=-90),transient=True)
    comp=actor.get_component_by_class(u.SkeletalMeshComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,v(0,575,130),u.Rotator(yaw=-90),transient=True)
    cap=cam.get_component_by_class(u.SceneCaptureComponent2D)
    cap.set_editor_property("capture_every_frame",False)
    cap.set_editor_property("capture_on_movement",False)
    cap.set_editor_property("always_persist_rendering_state",True)
    cap.set_editor_property("capture_source",u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rl=u.RenderingLibrary
    rt=rl.create_render_target2d(world,1280,720,u.TextureRenderTargetFormat.RTF_RGBA8)
    cap.set_editor_property("texture_target",rt)
    rows=[]
    load=u.EditorAssetLibrary.load_asset
    for rev in (("f","Body04") if body else ("b","f")):
        mesh=load(base+"FitB_v03/SK_QY_"+("Body04Study" if rev=="Body04" else "FitB03"+rev))
        assert mesh and len(mesh.get_all_morph_target_names())==39
        comp.set_skeletal_mesh_asset(mesh)
        for frame in (*range(72,80),*range(315,327)):
            line=re.search(r"M1Sample frame="+str(frame)+r" .+",source)[0]
            assert "lock=1" in line and "input=(0.00,-1.00," in line
            def coords(label):
                return list(map(float,re.search(" "+label+r"=\(([^)]+)\)",line)[1].split(",")))
            x,y,z=coords("p")
            dx,dy=coords("face")
            ex,ey,ez=coords("eye")
            yaw,pitch=map(float,re.search(r" yaw=([-\d.]+) pitch=([-\d.]+)",line).groups())
            radius=round(math.hypot(x,y))
            assert radius in (66,108)
            # Positive swept angle about the target selects CircleL in FCircleStep.
            phase=(1/6+(frame-(65 if radius==66 else 305))/(15 if radius==66 else 12))%1
            clip="CircleL%03d"%radius
            anim=load(base+"FitB_v01/A_QY_"+clip)
            assert anim
            rot=math.degrees(math.atan2(dy,dx))
            actor.set_actor_location_and_rotation(v(0,350,0),u.Rotator(yaw=rot),False,True)
            stats=u.FitBPreview.sample(comp,anim,phase,True,.58,0.)
            assert stats!="INVALID"
            if body:
                cap.set_editor_property("camera_cut_this_frame",True)
                u.FitBPreview.capture(cap)
                assert stats==u.FitBPreview.sample(comp,anim,phase,True,.58,0.)
            point=v(ex-x,350+ey-y,ez)
            for kind,fov,look in (("Player",83.9329,u.Rotator(yaw=yaw,pitch=pitch)),
                                  ("Zoom",30,u.MathLibrary.find_look_at_rotation(point,v(0,350,76)))):
                cam.set_actor_location_and_rotation(point,look,False,True)
                cap.set_editor_property("fov_angle",fov)
                for _ in range(3):u.FitBPreview.capture(cap)
                name=f"{rev}_{kind}_{frame:03}"
                rl.export_render_target(world,rt,str(dest),name+".png")
                finish(dest/(name+".png"))
            rows.append(dict(frame=frame,rev=rev,clip=clip,phase=phase,yaw=yaw,actor=rot,stats=stats))
    (dest/"sample.json").write_text(json.dumps(rows,indent=1))
    cap.set_editor_property("texture_target",None)
    actors.destroy_actor(cam)
    actors.destroy_actor(actor)
    rl.release_render_target2d(rt)
    del mesh,comp,cam,cap,actor,rt,world,actors
    u.log("WEAR IMAGES PASS")

focus()
