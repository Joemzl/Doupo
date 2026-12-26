"""Offscreen review. Run only against the disposable UE project."""
from pathlib import Path
import unreal as u


def main():
    root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root == Path(__file__).resolve().parents[6]/'Saved'/'TA09'
    folder=root/'review'
    folder.mkdir(exist_ok=True)
    dest="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/"
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    V=u.Vector
    R=u.Rotator
    lib=u.RenderingLibrary
    spawn=actors.spawn_actor_from_class
    mesh=u.load_asset(dest+'SK_XiaoYan_Teen_QingYi')
    actor=spawn(u.SkeletalMeshActor,V())
    comp=actor.skeletal_mesh_component
    comp.set_skeletal_mesh_asset(mesh)


    for yaw,pitch,lux in [(150,-40,4.2),(-60,-25,1.9),(15,-12,2.6)]:
        sun=spawn(u.DirectionalLight,V(0,0,320),R(0,pitch,yaw))
        sun.get_component_by_class(u.DirectionalLightComponent).set_intensity(lux)
        sun.get_component_by_class(u.DirectionalLightComponent).set_cast_shadows(False)
    capture=spawn(u.SceneCapture2D,V(420,0,88))
    sc=capture.get_component_by_class(u.SceneCaptureComponent2D)
    sc.set_editor_property("capture_every_frame",False)
    sc.set_editor_property("capture_on_movement",False)
    sc.set_editor_property("capture_source",u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    sc.set_editor_property("projection_type",u.CameraProjectionMode.ORTHOGRAPHIC)
    tex=lib.create_render_target2d(world,640,800,u.TextureRenderTargetFormat.RTF_RGBA8)
    sc.set_editor_property("texture_target",tex)
    for s in ("r.EyeAdaptationQuality 0","r.DefaultFeature.AutoExposure 0","r.AntiAliasingMethod 1","r.MotionBlurQuality 0","r.ScreenPercentage 100"):
        u.SystemLibrary.execute_console_command(world,s)
    shots=[("Idle",0,0,86,153),("Idle",1,162,86,153),("Idle",.4,-12,152,44),("Run",.15,55,82,158),("Punch1",.22,-70,85,174),("Punch2",.20,65,85,174),("Punch3",.32,-48,83,167),("Dodge",.14,35,80,156),("Pull",.18,60,85,176),("Burst",.28,74,78,185)]
    import math,json
    u.log("QY material "+str(comp.get_material(0)))
    u.SystemLibrary.execute_console_command(world,"Editor.AsyncAssetCompilationFinishAll")
    checks={}
    ref=json.loads((root/"reference.json").read_text(encoding="utf-8"))
    for name,spec in ref["clips"].items():
        seq=u.load_asset(dest+name)
        comp.play_animation(seq,False)
        comp.set_play_rate(0.)
        peak=0.
        for index,frame in enumerate(spec["poses"]):
            t=min(index/60,seq.get_play_length())
            comp.set_position(t,False)
            # A non-realtime editor world does not tick its single-node instance.
            comp.override_animation_data(seq,False,False,t,0.)
            for bone,expected in frame.items():
                p=comp.get_socket_location(bone)
                peak=max(peak,math.dist(expected,(p.x,p.y,p.z)))
        u.log(f"QY {name} component peak {peak:.5f} cm")
        checks[name]=dict(samples=len(spec["poses"]),component_peak_cm=peak)
    (root/"component.json").write_text(json.dumps(checks,indent=2))

    shots += [("Idle",.4,-12,152,44),("Idle",.4,-12,152,44),("Punch1",.22,-45,132,72),("Punch2",.2,50,126,72),("Punch1",.22,-45,132,72),("Punch2",.2,50,126,72)]
    for idx,(clip,t,az,z,width) in enumerate(shots):
        anim=u.load_asset(dest+"A_QY_"+clip)
        comp.play_animation(anim,False)
        comp.set_play_rate(0)
        comp.set_position(t,False)
        for key in ("Blink","Fist_L","Fist_R"):
            val = (0.5 if idx==10 else 1.0 if idx==11 else 0.0) if key=="Blink" else float(idx<14 and clip in ("Punch1","Punch2","Punch3","Burst") and (idx<12 or key==("Fist_L" if idx==12 else "Fist_R")))
            comp.set_morph_target(key,val)
        comp.override_animation_data(u.load_asset(dest+"A_QY_"+clip),False,False,t,0.)
        sc.set_editor_property("ortho_width",float(width))
        a=math.radians(az)
        target=V(46 if idx>=12 else 0,0,z)
        capture.set_actor_location_and_rotation(target+V(430*math.cos(a),430*math.sin(a),0),R(0,0,180+az),False,False)
        sc.capture_scene()
        lib.export_render_target(world,tex,str(folder),f"{idx:02}_{clip}.png")
        u.log(f"QY capture {idx} {clip} {t} {comp.get_socket_location('hand_l')}")
    assert max(v["component_peak_cm"] for v in checks.values())<.5


main()
