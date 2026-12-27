"""Apply the approved Bake03Jaw *once*, before final tangent generation and baking."""
from pathlib import Path
from hashlib import sha256
import json,numpy as np
def arr(seq,key,d=3,kind="f"):
    a=np.empty((len(seq),d),kind)
    seq.foreach_get(key,a.ravel())
    return a
def signature(m):
    return [sha256(a.tobytes()).hexdigest() for a in (arr(m.vertices,"co"),arr(m.loops,"vertex_index",1,"i"))]
def patch(m,path=None):
    assert not m.get("TA10_Jaw03"),"Jaw03 was already applied"
    p=Path(path) if path else Path(__file__).with_name("jaw03.json")
    data=json.loads(p.read_bytes())
    assert signature(m)==data["signature"],"Requires the locked head and original loop order"
    ids=np.array(data["loops"],dtype=int)
    values=np.array(data["normal"],dtype="f")
    field=arr(m.corner_normals,"vector")
    assert np.isfinite(values).all() and len(ids)==len(np.unique(ids))==3149
    original=field.copy()
    field[ids]=values
    m.normals_split_custom_set(field.tolist())
    m.update()
    check=arr(m.corner_normals,"vector")
    outside=np.ones(len(field),bool)
    outside[ids]=False
    drift=float(np.linalg.norm((check-original)[outside],axis=1).max())
    assert drift<.001,drift
    m["TA10_Jaw03"]="v1"
    return ids,drift
def build():
    import runpy,bpy
    tool=Path(__file__).resolve().parent
    body=runpy.run_path(str(tool/"body04.py"))
    study,_=body["verify"](chin=True,save=False)
    m=study["obj"]["QY_Head_H35"].data
    x,y,z=(arr(m.vertices,"co")*1000).T
    mask=(abs(x)<30)&(y<-45)&(z>1454)&(z<1499)
    ix=np.flatnonzero(mask[arr(m.loops,"vertex_index",1,"i").ravel()])
    assert mask.sum()==525 and len(ix)==3149
    out=body["home"]/"jaw03.json"
    data=dict(name="QY_Head_H35",signature=signature(m),loops=ix.tolist(),normal=arr(m.corner_normals,"vector")[ix].tolist())
    out.write_text(json.dumps(data,separators=(",",":"))+"\n")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(body["home"].parent/"UV04/UV04.blend")) as (lib,dst):dst.objects=[data["name"]]
    mesh=dst.objects[0].data
    ids,drift=patch(mesh,out)
    mesh.calc_tangents(uvmap="Atlas04")
    tans=arr(mesh.loops,"tangent")
    assert abs(np.linalg.norm(tans,axis=1)-1).max()<.001
    print("JAW03 PASS",len(ids),drift)
if __name__=="__main__":build()
