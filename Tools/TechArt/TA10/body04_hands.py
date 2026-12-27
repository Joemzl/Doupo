"""Cold-open the bound copy independently. Reconstruct the two C3 surfaces in UE bone space."""
import bpy,numpy as np,json
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
base=Path(__file__).resolve().parents[3]
folder=base/"Saved/TA10/Body04"
ue=base/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE"
ref=json.loads((ue/"Hand02_readback.json").read_bytes())["ref"]
hands=json.loads((ue/"Hand02_closed.json").read_bytes())["hands"]
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(folder/"Body04_bound.blend")) as (lib,dst):
    dst.collections=["TA10_Body04"]
group=dst.collections[0]
bpy.context.scene.collection.children.link(group)
obs=group.objects
rig=obs["Armature"]
assert len(rig.data.bones)==22 and len(obs)==64
assert all(any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers) for o in obs if o.type=="MESH")
assert all(not o.data.shape_keys or (not o.data.shape_keys.animation_data and not any(k.value for k in o.data.shape_keys.key_blocks)) for o in obs if o.type=="MESH")
assert not rig.animation_data and all(np.allclose(b.matrix_basis,Matrix.Identity(4),atol=1.e-6) for b in rig.pose.bones)
data={}
for name in ("QY_Tail_L","QY_Belt","QY_Head_H35","Iris_L","QY_Tunic","QY_Sleeve_L","QY_Cuff_L"):
    print(name,[m.name for m in obs[name].data.materials])
for bone,parts in hands.items():
    row=ref[bone]
    inv=np.linalg.inv(np.array(Matrix.LocRotScale(Vector(row[:3]),Quaternion(row[3:]),None),float))
    data[bone]={}
    for label,item in parts.items():
        s=bone[-1].upper()
        o=obs[("QY_Palm" if label=="Palm" else "Digit_"+label)+"_"+s]
        m=o.data
        source=m.shape_keys.key_blocks["Fist_"+s].data if m.shape_keys else m.vertices
        p=np.array([v.co[:] for v in source])[:,[1,0,2]]*[-100.,-100.,100.]
        q=(p@inv[:3,:3].T+inv[:3,3]).round(5)
        tris=[list(f.vertices) for f in m.polygons]
        assert tris==item["triangles"] and np.array_equal(q,item["vertices"]),label
        data[bone][label]=[len(q),len(tris)]
print(data)
(folder/"hands.json").write_text(json.dumps(data))
