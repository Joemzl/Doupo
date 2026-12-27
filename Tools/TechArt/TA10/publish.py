"""Blender background, from repository root. No overwrite of a published rig."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import bpy

BASE = Path(__file__).resolve().parents[3]
DIR = BASE / "SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10"
FILE = DIR / "QY_01_TA10_v01.blend"
MANIFEST = FILE.with_suffix(".json")
spec = runpy.run_path(str(DIR / "rig.py"))


def rows(rig):
    return {b.name: dict(parent=b.parent.name if b.parent else None,
                         deform=b.use_deform, head_m=list(b.head_local),
                         tail_m=list(b.tail_local), rest=[list(r) for r in b.matrix_local])
            for b in rig.data.bones}


def check():
    bpy.ops.wm.open_mainfile(filepath=str(FILE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig, = bpy.data.objects
    assert rig.name == "Armature" and rig.type == "ARMATURE"
    assert len(bpy.data.armatures) == 1 and not any((bpy.data.meshes, bpy.data.actions,
        bpy.data.libraries, bpy.data.texts, bpy.data.materials))
    assert rig.matrix_world.is_identity and not rig.animation_data
    assert rig["protocol"] == "QY_01" and rig["release"] == "TA10_v01"
    assert scene.unit_settings.scale_length == 1 and scene.render.fps == 60
    assert len(rig.data.bones) == 22 and all(p.matrix_basis.is_identity for p in rig.pose.bones)
    ref = spec["build_rig"]("ComparisonOnly")
    assert rows(rig) == rows(ref)
    return rows(rig)


if __name__ == "__main__":
    if not FILE.exists() and not MANIFEST.exists():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = 1
        scene.render.fps, scene.render.fps_base = 60, 1
        scene.frame_start, scene.frame_end = 1, 61
        rig = spec["build_rig"]()
        rig["release"] = "TA10_v01"
        rig.show_in_front = True
        for pose in rig.pose.bones:
            pose.rotation_mode = "QUATERNION"
        bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
    manifest = dict(protocol="QY_01", release="TA10_v01", source="709ebc1 Rig/rig.py",
                    blender=bpy.app.version_string, file=FILE.name,
                    sha256=sha256(FILE.read_bytes()).hexdigest(), bones=check())
    if MANIFEST.exists():
        old = json.loads(MANIFEST.read_text(encoding="utf8"))
        assert manifest["sha256"] == old["sha256"] and manifest["bones"] == old["bones"]
    else:
        MANIFEST.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    print("TA10 RIG PASS",manifest["sha256"])
