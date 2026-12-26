"""Unattended UE 5.8 Play In Editor smoke test, no seeking or manual pose injection."""
from pathlib import Path
import json
import time
import traceback
import unreal as u


def main():
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root == Path(__file__).resolve().parents[6]/'Saved'/'TA09'
    dest = '/Game/Doupo/Characters/XiaoYan/Teen/QingYi/'
    editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    actor = actors.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector())
    actor.skeletal_mesh_component.set_skeletal_mesh_asset(u.load_asset(dest+'SK_XiaoYan_Teen_QingYi'))
    names = "Idle Run Dodge Punch1 Punch2 Punch3 Pull Burst".split()
    begin = time.monotonic()
    ref = json.loads((root/"reference.json").read_text(encoding="utf8"))
    if ref.get("travel"):
        assert not ref["probe"]
        names = [n[5:] for n in ref["clips"]]
    clips = {n:u.load_asset(dest+'A_QY_'+n) for n in names}
    report = {}
    current = None
    rows = []
    ending = False

    def tick(dt):
        nonlocal current, rows, ending
        try:
            if ending:
                if levels.is_in_play_in_editor() and time.monotonic()-begin<55:
                    return
                u.unregister_slate_post_tick_callback(handle)
                u.EditorPythonScripting.set_keep_python_script_alive(False)
                return
            if time.monotonic()-begin>45:
                raise TimeoutError("No PIE progression")
            w=editor.get_game_world()
            if not w or not levels.is_in_play_in_editor():
                return
            a=u.GameplayStatics.get_all_actors_of_class(w,u.SkeletalMeshActor)
            if not a:
                return
            c=a[0].skeletal_mesh_component
            if current is not None:
                left,right=c.get_socket_location("hand_l"),c.get_socket_location("hand_r")
                rows.append((c.get_position(),left.x,right.x,c.get_socket_location("root").length()))
                if c.is_playing():
                    return
                t,l,r,d=zip(*rows)
                report[current]=dict(ticks=len(rows),last=t[-1],left_range_cm=max(l)-min(l),
                                     right_range_cm=max(r)-min(r),root_peak_cm=max(d))
                u.log("QY playback "+current+" "+str(report[current]))
                assert len(rows)>2 and t[-1]>.95*clips[current].get_play_length()
                assert max(max(l)-min(l),max(r)-min(r))>.1 and max(d)<.001
            if names:
                current=names.pop(0)
                c.play_animation(clips[current],False)
                rows=[]
                return
            (root/'played.json').write_text(json.dumps(report,indent=2))
            u.log('QY PIE PASS')
        except Exception:
            u.log_error(traceback.format_exc())
        ending=True
        levels.editor_request_end_play()

    levels.editor_request_begin_play()
    u.EditorPythonScripting.set_keep_python_script_alive(True)
    handle=u.register_slate_post_tick_callback(tick)


main()
