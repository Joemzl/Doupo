"""Closed Hand02 triangle soup grouped by part, UE bone-local cm. No rendering required."""
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
import bpy, runpy, json
import numpy as np

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/"fit_hand_contact.py"))
base = api["h2"]
digest = api["batch"]["digest"]
path = api["fit"]["DIR"]/"compressed.json"
out = api["d"]/"Hand02_closed.json"
assert __debug__ and digest(base)=="02fefe363f6b79bb52d444fa2b56146aa2fb1dd459020d2eac8cc304873408bd"
data = json.loads(path.read_text("utf8"))
ue = json.loads((base.parent/"UE/ue_short.json").read_text("utf8"))
parts = ["Palm","Thumb","Index","Middle","Ring","Pinky"]
result = dict(version=1,source="2c9e153/"+base.name,sha256=digest(base),pose="Fist=1",units="cm",
              frame="UE hand local",indices="zero based per part, two sided",hands={})
report = dict(engine=ue["engine"],packages={k:v for k,v in ue["packages"].items() if "Skeleton" in k or "Punch" in k},
              ref={},residuals={},events={})


def matrix(row):
    return np.array(Matrix.LocRotScale(Vector(row[:3]),Quaternion(row[3:]),None),float)


def apply(p,m):
    return p@m[:3,:3].T+m[:3,3]


def xyz(vertices):
    a = np.empty(3*len(vertices),np.float32)
    vertices.foreach_get("co",a)
    return a.reshape(-1,3)[:,[1,0,2]]*[-100.,-100.,100.]


bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
bones = set(bpy.data.objects["Armature"].data.bones.keys())
inv = {k:np.linalg.inv(matrix(v)) for k,v in data["rest"].items()}
assert bones==set(inv) and len(bones)==22
for side in "lr":
    bone = "hand_"+side
    result["hands"][bone] = {}
    report["ref"][bone] = data["rest"][bone]
    for label in parts:
        name = ("QY_Palm" if label=="Palm" else "Digit_"+label)+"_"+side.upper()
        obj = bpy.data.objects[name]
        assert obj.matrix_world.is_identity
        m = obj.data
        p = xyz(m.shape_keys.key_blocks["Fist_"+side.upper()].data) if m.shape_keys else xyz(m.vertices)
        local = apply(p,inv[bone]).round(5)
        tri = np.array([f.vertices[:] for f in m.polygons],int)
        assert tri.shape[1]==3 and tri.min()>=0 and tri.max()<len(p)
        skin = {}
        for v in m.vertices:
            w = {obj.vertex_groups[g.group].name:g.weight for g in v.groups if obj.vertex_groups[g.group].name in bones}
            assert abs(sum(w.values())-1)<1.e-5
            for b,value in w.items():
                skin.setdefault(b,np.zeros(len(p)))[v.index] = value
        rigid = skin[bone]>.999999
        row = dict(vertices=local.tolist(),triangles=tri.tolist())
        # Preserve non-rigid wrist influences separately. They are not a second collision surface.
        soft = []
        for b,weights in skin.items():
            if b==bone:
                continue
            for i in np.flatnonzero(weights>0):
                soft.append([int(i),b,float(weights[i]),*apply(p[i],inv[b]).round(5).tolist()])
        if soft:
            row["other_weights"] = soft
        result["hands"][bone][label] = row
        err = 0.
        for clip,seq in data.items():
            if clip=="rest" or (rigid.all() and err==0):
                continue
            for frame in seq.values():
                pred = apply(local,matrix(frame[bone]))
                truth = sum(apply(p,matrix(frame[b])@inv[b])*w[:,None] for b,w in skin.items())
                err = max(err,float(np.linalg.norm(pred-truth,axis=1).max()))
        report["residuals"][name] = dict(vertices=len(p),triangles=len(tri),soft=int((~rigid).sum()),
             hand_zero=int((skin[bone]==0).sum()),rigid_error_cm=err,
             rest_error_cm=float(np.linalg.norm(apply(local,matrix(data["rest"][bone]))-p,axis=1).max()))
out.write_text(json.dumps(result,separators=(",",":"),allow_nan=False),encoding="ascii")
loaded = json.loads(out.read_text("ascii"))
assert loaded==result
reference = json.loads((base.parent/"Hand02_contact.json").read_text("utf8"))["Hand02"]
for i,(side,t) in enumerate(zip("lrl",(.22,.20,.32)),1):
    key = "Punch"+str(i)
    poses = data["A_QY_"+key]
    t0 = min(poses,key=lambda k:abs(float(k)-t))
    assert abs(float(t0)-t)<1e-6
    b = "hand_"+side
    groups = loaded["hands"][b]
    frame = poses[t0]
    pts = []
    for label in parts:
        row = groups[label]
        p = apply(np.array(row["vertices"]),matrix(frame[b]))
        delta = np.zeros_like(p)
        for j,k,w,x,y,z in row.get("other_weights",[]):
            delta[j] += w*(apply(np.array([x,y,z]),matrix(frame[k]))-p[j])
        pts.extend(p+delta)
    p = np.array(pts)
    limit = p[:,0].max()
    front = p[p[:,0]>=limit-2]
    band = [limit,front[:,1].mean(),front[:,2].min(),front[:,2].max()]
    source = reference[key]["hand_cm"]
    report["events"][key] = dict(time_s=t,hand=b,transform=frame[b],compressed_cm=band,blender_cm=source)
    print(key,band,source)
    assert abs(limit-source[0])<.5
report["sha256"] = digest(out)
(api["d"]/"Hand02_readback.json").write_text(json.dumps(report,indent=2,allow_nan=False))
print("PASS",report["sha256"],flush=True)
