"""Blender background check, pass v03 model and ENV-02 target GLB after --."""
import hashlib
import json
import math
import runpy
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

api = runpy.run_path(str(Path(__file__).with_name("export.py")))
out = api["OUT"]
model, target = [Path(x).resolve() for x in sys.argv[sys.argv.index("--")+1:]]
ref = json.loads((out/"reference.json").read_text())
assert hashlib.sha256(model.read_bytes()).hexdigest() == ref["inputs"][model.name]
samples = json.loads((out/"hands.json").read_text())
blob = target.read_bytes()
assert hashlib.sha256(blob).hexdigest() == "7e74c11160fc3ca3a4460dda1f2326098c387a6f1532d8a409df96a2fa0a84cb"
length = struct.unpack_from("<I", blob, 12)[0]
gltf = json.loads(blob[20:20+length])


def array(index, dtype):
    acc = gltf["accessors"][index]
    view = gltf["bufferViews"][acc["bufferView"]]
    return np.frombuffer(blob, dtype, count=acc["count"]*(3 if acc["type"]=="VEC3" else 1),
                         offset=28+length+view.get("byteOffset",0)+acc.get("byteOffset",0))


# Same 108 cm setup and target yaw as ANIM-02/V02/measure.py.
xyz = array(0,"<f4").reshape(-1,3)[:,[0,2,1]] * [-100,-100,100]
tree = BVHTree.FromPolygons(xyz.tolist(),array(-1,"<u4").reshape(-1,3).tolist(),all_triangles=True)
with bpy.data.libraries.load(str(model)) as (src,dst):
    dst.objects = [n for n in src.objects if n.startswith(("Palm","Finger","Thumb","Nail","Knuckle"))]
for obj in dst.objects:
    bpy.context.collection.objects.link(obj)
bpy.context.view_layer.update()
points = {"l":[], "r":[]}
for obj in dst.objects:
    bone = obj.get("bone","")
    if bone not in ("hand_l","hand_r"):
        continue
    side = bone[-1]
    key = obj.data.shape_keys and obj.data.shape_keys.key_blocks.get("Fist_"+side.upper())
    for v in obj.data.vertices:
        co = obj.matrix_world @ (key.data[v.index].co if key else v.co)
        weights = api["skin"](obj.name,bone,obj.matrix_world @ v.co)
        points[side].append((Vector((-100*co.y,-100*co.x,100*co.z)),weights))


def transform(values):
    return Matrix.LocRotScale(Vector(values[:3]),Quaternion(values[3:]),Vector((1,1,1)))


rest = {k:transform(v).inverted() for k,v in samples["rest"].items()}
result = []
for row in samples["punches"]:
    j = row["punch"]
    side = "r" if j==2 else "l"
    matrices = {k:transform(v) @ rest[k] for k,v in row["bones"].items()}
    sw = max(0,row["age"]-.075)
    angle = 1.6*math.sin(sw*38)*math.exp(-10*sw)
    inv = Quaternion((0,1,0),-math.radians(angle))
    axis = inv @ Vector((1,0,0))
    front,gap = -999,999
    assert len(points[side])>=670
    for co,weights in points[side]:
        x,y,z = sum(((matrices[k] @ co)*w for k,w in weights.items()),Vector())
        if x>front:
            front,right,height = x,y,z
        start = inv @ Vector((-108,y,z))
        hit = tree.ray_cast(start,axis,155)[0]
        if hit is not None:
            gap = min(gap,(hit-start).length-x)
    frame = row["frame"]
    label = "contact" if frame<0 else (86,102,123)[j-1]+frame
    result.append([j,label,*[round(f,3) for f in (front,right,height,gap)]])
    print("QY strike",result[-1])
assert len(result)==15 and all(109<r[4]<117 and abs(r[5])<1 for r in result)
(out/"strike.json").write_text(json.dumps(result))
