"""Cast through the camera used by NeckProbe 0.75. Inspect first hits and underlying layers."""
import bpy,math,json,re
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
from collections import Counter
root=Path(__file__).resolve().parents[3]/"Saved/TA10"
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(root/"Body04/Body04_bound.blend")) as (lib,dst):
    dst.collections=["TA10_Body04"]
g=dst.collections[0]
bpy.context.scene.collection.children.link(g)
rig=g.objects["Armature"]
head=rig.pose.bones["head"]
head.rotation_mode="QUATERNION"
head.rotation_quaternion=Quaternion(head.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0)),math.radians(16))
rows=json.loads((root/"BWear/Wear/Bake03Jaw/Mip0/face.json").read_bytes())
keys=dict(re.findall(r"(\w+)=([.0-9-]+)/",next(r["stats"] for r in rows if r["name"]=="Down2_lit")))
for o in g.objects:
    if o.type=="MESH" and o.data.shape_keys:
        for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=float(keys[k.name])
bpy.context.view_layer.update()
dep=bpy.context.evaluated_depsgraph_get()
trees={o.name:BVHTree.FromObject(o,dep) for o in g.objects if o.type=="MESH"}
h=head.head
a=math.radians(-38)
pos=h+Vector((1.4*math.sin(a),-1.4*math.cos(a),.11))
f=(h+Vector((0,0,.04))-pos).normalized()
right=f.cross(Vector((0,0,1))).normalized()
up=right.cross(f).normalized()
def hit(x,y):
    d=(f+((x+.5-384)*right+(384-y-.5)*up)*math.tan(math.radians(10.5))/384).normalized()
    layers=[]
    for n,tree in trees.items():
        p,b,i,t=tree.ray_cast(pos,d)
        if p:layers.append((round(t*1000,4),n,i,round(-d.dot(b),3)))
    return sorted(layers)
r={str(y):[hit(x,y)[:4] for x in range(420,469)] for y in range(600,647)}
print("head",h,"cam",pos)
for y in range(605,645,4):
    print(y,"".join({"QY_Neck":"N","QY_Tunic":"T","QY_Collar":"C","QY_Cord_L":"L","QY_Cord_R":"R","QY_Head_H35":"H"}.get(a[0][1],"?") for a in r[str(y)]))
for n in ("QY_Neck","QY_Collar","QY_Tunic","QY_Cord_R","QY_Cord_L"):
    for k in ("QY_Neck","QY_Collar","QY_Tunic","QY_Cord_R","QY_Cord_L"):
        if k>n:print(n,k,len(trees[n].overlap(trees[k])))
(root/"Body04/neck.json").write_text(json.dumps(r))
