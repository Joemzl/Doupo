"""Blender 5.3 -- <released blend> <sha256>, or -- <published V03> --probe."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy as b

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
OUT = ROOT / "Saved/TA09"
CONTENT = Path("Content/Doupo/Characters/XiaoYan/Teen/QingYi")
NAMES = ["A_QY_Run" + side for side in ("Left", "Right", "Back")]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


def baseline():
    packages = record("v03.json")["packages"]
    packages.update(record("R4.json")["changed_packages"])
    packages["SK_XiaoYan_Teen_QingYi.uasset"] = record("v04.json")["sk_sha256"]
    packages["A_QY_Dodge.uasset"] = record("DodgeV03.json")["new_asset"]
    assert len(packages) == 11
    for folder in (ROOT / CONTENT, OUT / CONTENT):
        for name, digest in packages.items():
            assert sha(folder / name) == digest, name
    return packages


def main():
    source, expected = sys.argv[sys.argv.index("--")+1:]
    path = Path(source).resolve()
    probe = expected == "--probe"
    if probe:
        expected = record("DodgeV03.json")["inputs"]["XiaoYan_Teen_QingYi_ANIM02_v03.blend"]
    assert len(expected) == 64 and sha(path) == expected.lower(), "source hash"
    assert Path.cwd() == ROOT and (OUT / "QY.uproject").is_file()
    assert not (OUT / "reference.json").exists(), "use a fresh copy"
    hashes = baseline()
    assert {p.name for p in (OUT / CONTENT).glob("*.uasset")} == set(hashes)
    api = runpy.run_path(str(HERE / "export.py"))
    bake = api["animate"]
    assert api["OUT"] == OUT and api["API"]["VERSION"] == "QY_01"
    b.ops.wm.read_factory_settings(use_empty=True)
    scene = b.context.scene
    scene.render.fps = 60
    rig = api["API"]["build_rig"]()
    rig.data.transform(api["T"])
    api["select"](rig)
    b.ops.object.mode_set(mode="EDIT")
    b.ops.object.mode_set(mode="OBJECT")
    scene.unit_settings.scale_length = .01
    b.context.view_layer.update()
    bake.__globals__["NAMES"] = ["A_QY_Run"] if probe else NAMES
    clips = bake(path, rig, scene)
    if probe:
        # Never use a production name for the scratch copy of the forward run.
        (OUT / "A_QY_Run.fbx").rename(OUT / "TA09_RunProbe.fbx")
        clips["TA09_RunProbe"] = clips.pop("A_QY_Run")
    for name, spec in clips.items():
        assert abs(spec["seconds"] - .6) < 1e-6 and spec["steps"] == 36
        first, last = spec["poses"][0], spec["poses"][-1]
        assert len(first) == 22 and len(spec["poses"]) == 37
        assert max(abs(x-y) for k in first for x,y in zip(first[k],last[k])) < .01, name
    assert sha(path) == expected.lower()
    data = dict(travel=True, probe=probe, input_sha256=expected.lower(), baseline=hashes,
                height=record("v03.json")["height"], morphs=record("v04.json")["morphs"],
                clips=clips, fbx={n:sha(OUT / (n+".fbx")) for n in clips})
    (OUT / "reference.json").write_text(json.dumps(data), encoding="utf8")


if __name__ == "__main__":
    main()
