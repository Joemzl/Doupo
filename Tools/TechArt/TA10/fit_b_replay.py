"""Blender 5.3. Use with an independent Study copy. Does not save or start playback."""
from pathlib import Path
import bpy, json, sys, hashlib
from mathutils.bvhtree import BVHTree
import numpy as np


def apply(folder,frame):
    folder = Path(folder)
    data = json.loads((folder/"poses.json").read_bytes())
    file = folder/"panels.npz"
    assert hashlib.sha256(file.read_bytes()).hexdigest()==data["panels"]
    source = Path(bpy.data.filepath)
    assert source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==data["source"]
    pose = data["poses"][str(frame)]
    obs = bpy.data.objects
    rig = obs["Armature"]
    assert not rig.animation_data or not rig.animation_data.action
    for name,row in pose["bones"].items():
        bone = rig.pose.bones[name]
        bone.rotation_quaternion = row[:4]
        bone.location = row[4:]
    for k in rig.keys():
        if k.startswith(("Look","Test_")):
            rig[k] = 0.
    for k,t in pose["controls"].items():
        rig[k] = t
    rig.update_tag()
    prefix = str(frame)+"_"
    with np.load(file,allow_pickle=False) as z:
        parts = [name for name in z.files if name.startswith(prefix)]
        assert len(parts)==8
        for k in parts:
            o = obs[k[len(prefix):]]
            key = o.data.shape_keys.key_blocks.get("StudyFrame") or o.shape_key_add(name="StudyFrame",from_mix=False)
            key.data.foreach_set("co",z[k].ravel())
            key.value = 1
            o.data.update()
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    def tree(name):
        return BVHTree.FromObject(obs[name],dep)
    counts = {}
    for a in ("QY_FrontFlap","QY_Facing_L","QY_Tail_L","QY_Lining_L"):
        mesh = tree(a)
        for b in ("Digit_Ring_L","QY_Palm_L","QY_Trouser_L"):
            counts[a+"/"+b] = len(mesh.overlap(tree(b)))
    for pair,n in counts.items():
        if not pair.startswith("QY_Lining"):
            assert pose["sample"]["hits"].get(pair,0)==n,(frame,pair,n)
    print("FRAME",frame,counts)
    return counts


if __name__=="__main__":
    path,*frames = sys.argv[sys.argv.index("--")+1:]
    for f in frames:
        apply(path,int(f))
