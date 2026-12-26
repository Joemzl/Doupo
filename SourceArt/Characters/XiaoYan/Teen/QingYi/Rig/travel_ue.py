"""UE Python commandlet, isolated QY project only. Run twice for cold reload."""
from pathlib import Path
import hashlib
import json
import runpy
import unreal as u

HERE = Path(__file__).resolve().parent
api = runpy.run_path(str(HERE / "ue_build.py"), run_name="qy_helpers")
root, ref, lib = api["ROOT"], api["ref"], api["lib"]
dest = api["DEST"] + "/"
folder = Path("Content") / dest.removeprefix("/Game/")
assert ref.get("travel") is True
names = (["TA09_RunProbe"] if ref["probe"] else
         ["A_QY_RunLeft", "A_QY_RunRight", "A_QY_RunBack"])
assert set(ref["clips"]) == set(names) == set(ref["fbx"])


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def unchanged():
    assert len(ref["baseline"]) == 11
    for parent in (root, HERE.parents[5]):
        for file, digest in ref["baseline"].items():
            assert sha(parent / folder / file) == digest, file


def poses(seq, bones, mode, hz=60):
    assert abs(seq.get_play_length() - .6) < 1e-5
    ext = u.AnimPoseExtensions
    options = u.AnimPoseEvaluationOptions()
    options.set_editor_property("evaluation_type", mode)
    rows = []
    for i in range(round(.6*hz)+1):
        pose = ext.get_anim_pose_at_time(seq, min(i/hz,seq.get_play_length()), options)
        row = {}
        for bone in bones:
            tr = ext.get_bone_pose(pose, bone, u.AnimPoseSpaces.WORLD)
            p,q = tr.translation,tr.rotation
            scale = tr.scale3d
            assert max(abs(s-1) for s in (scale.x,scale.y,scale.z)) < .001
            if bone == "root":
                assert p.length() < .001 and abs(q.w) > .9999
            row[bone] = [p.x,p.y,p.z,q.w,q.x,q.y,q.z]
        rows.append(row)
    return rows


unchanged()
mesh = lib.load_asset(dest + api["SK"])
skeleton = mesh.get_editor_property("skeleton")
assert skeleton == lib.load_asset(dest + api["SK"] + "_Skeleton")
for n in names:
    assert sha(root / (n + ".fbx")) == ref["fbx"][n]
    assert n + ".uasset" not in ref["baseline"]
    assert len(ref["clips"][n]["poses"]) == 37
existing = [n for n in names if lib.does_asset_exist(dest+n)]
assert not existing or existing == names, "incomplete import, use a fresh copy"
if existing:
    seqs = [lib.load_asset(dest+n) for n in names]
else:
    seqs = [api["load_fbx"](n, skeleton) for n in names]
api["inspect"](mesh,skeleton,seqs)
if not existing:
    for anim in seqs:
        assert lib.save_loaded_asset(anim, only_if_is_dirty=False)
else:
    bones = json.loads((root/"verified.json").read_text(encoding="utf8"))["bones"]
    seqs.append(lib.load_asset(dest+"A_QY_Run"))
    ext = u.AnimPoseExtensions
    initial = ext.get_anim_pose_at_time(seqs[0], 0., u.AnimPoseEvaluationOptions())
    rest = {}
    for bone in bones:
        tr = ext.get_ref_bone_pose(initial, bone, u.AnimPoseSpaces.WORLD)
        p,q = tr.translation,tr.rotation
        rest[bone] = [p.x,p.y,p.z,q.w,q.x,q.y,q.z]
    (root/"travel_rest.json").write_text(json.dumps(rest),encoding="utf8")
    modes = u.AnimDataEvalType
    motion = {}
    for label,mode in (("raw", modes.RAW), ("compressed", modes.COMPRESSED)):
        data = {seq.get_name():poses(seq,bones,mode,120) for seq in seqs}
        (root/(label+".json")).write_text(json.dumps(data),encoding="utf8")
        if label=="compressed":
            motion = {name:rows[::2] for name,rows in data.items()}
    (root/"travel_poses.json").write_text(json.dumps(motion),encoding="utf8")
unchanged()
expected = set(ref["baseline"]) | {n+".uasset" for n in names}
assert {p.name for p in (root/folder).glob("*.uasset")} == expected
u.log("QY TRAVEL " + ("RELOAD" if existing else "IMPORT") + " PASS")
