"""Offline finger in-between test on Hand02. Does not change the released body."""
from pathlib import Path
from hashlib import sha256
import json,runpy,math
import numpy as np
import bpy
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
hand = runpy.run_path(str(here/"fit_hand_contact.py"))
d = hand["d"]
fit = hand["fit"]
assert d==Path.cwd()/"Saved/TA10/HandAudit" and d.resolve()==d
out = d/"HandArc.blend"


def rings(data):
    return np.array([v.co for v in data]).reshape(-1,14,3)


def inbetween(a,b,t):
    """Transport the 14-point rings along the curve instead of crossing the finger axis."""
    ca,cb = a.mean(axis=1),b.mean(axis=1)
    da,db = a-ca[:,None,:],b-cb[:,None,:]
    # Use the rotation field of successive cross sections with continuous quaternion signs.
    centers = [(1-t)*ca[0]+t*cb[0]]
    prev = Quaternion()
    sections = []
    for j,(x,y) in enumerate(zip(da,db)):
        u,s,v = np.linalg.svd(x.T@y)
        r = v.T@np.diag([1,1,np.sign(np.linalg.det(v.T@u.T))])@u.T
        q = Matrix(r).to_quaternion()
        if q.dot(prev)<0:
            q.negate()
        prev = q
        turn = np.array(Quaternion(q.axis,q.angle*t).to_matrix())
        sections.append(((1-t)*x+t*(y@r))@turn.T)
        if j:
            va,vb = ca[j]-ca[j-1],cb[j]-cb[j-1]
            # Rotate adjacent tangents, preserving the length of each short segment.
            mid = (1-t)*va+t*(vb@r)
            length = (1-t)*np.linalg.norm(va)+t*np.linalg.norm(vb)
            step = (turn@mid)*length/max(1.e-9,np.linalg.norm(mid))
            centers.append(centers[-1]+step)
    return np.array(centers)[:,None,:]+np.array(sections)


def mid(o,a,b,t):
    p = inbetween(a,b,t)
    base = (1-t)*a+t*b
    center = p.mean(axis=1,keepdims=True)
    delta = p-base
    if "Thumb" not in o.name:
        return delta-.40*(center-base.mean(axis=1,keepdims=True))
    s = 1 if o.name.endswith("L") else -1
    radial = np.linspace(0,1,len(base))
    reach = np.minimum(1,radial*1.6)**1.5
    return (delta-delta.mean(axis=1,keepdims=True)) + (reach*4*t*(1-t))[:,None,None]*np.array([-.018*s,-.007,-.003])


def metric(p):
    c = p.mean(axis=1)
    delta = p-c[:,None,:]
    minor = np.linalg.svd(delta,compute_uv=False)[:,1]
    return minor, np.linalg.norm(np.diff(c,axis=0),axis=1).sum()


def add(obj,knots):
    s = obj.name[-1]
    keys = obj.data.shape_keys.key_blocks
    a,b = [rings(k.data) for k in list(keys)[:2]]
    for t,delta in knots.items():
        key = obj.shape_key_add(name="Arc%02d_"%int(100*t)+s,from_mix=False)
        p = a+delta
        key.data.foreach_set("co",p.astype(np.float32).ravel())
        drv = key.driver_add("value").driver
        var = drv.variables.new()
        var.name = "f"
        var.type = "SINGLE_PROP"
        var.targets[0].id = bpy.data.objects["Armature"]
        var.targets[0].data_path = '["Fist_'+s+'"]'
        drv.type = "SCRIPTED"
        drv.expression = f"max(0,1-abs(f*4-{int(t*4)}))"


def measure():
    result = []
    rig = bpy.data.objects["Armature"]
    digits = [o for o in bpy.context.scene.objects if o.name.startswith("Digit_")]
    for i in range(101):
        t = i/100
        fit["set_face"](0,0,0,t,t)
        dep = bpy.context.evaluated_depsgraph_get()
        row = {"t":t,"min_ring":10,"min_length":10,"intersections":{}}
        for o in digits:
            a,b = [rings(k.data) for k in list(o.data.shape_keys.key_blocks)[:2]]
            p = rings(o.evaluated_get(dep).data.vertices)
            if i in (0,100):
                assert abs(p-(a if i==0 else b)).max()<1e-6
            a1,a2 = metric(a)
            b1,b2 = metric(b)
            m,l = metric(p)
            ratio = m/((1-t)*a1+t*b1)
            j = int(ratio.argmin())
            if ratio[j]<row["min_ring"]:
                row.update(min_ring=float(ratio[j]),finger=o.name,ring=j)
            row["min_length"] = min(row["min_length"],float(l/((1-t)*a2+t*b2)))
        for s in "LR":
            objs = [o for o in digits if o.name.endswith(s)]
            meshes = [BVHTree.FromObject(o,dep) for o in objs]
            palm = BVHTree.FromObject(bpy.data.objects["QY_Palm_"+s],dep)
            digit_count = sum(len(m.overlap(prev)) for j,m in enumerate(meshes) for prev in meshes[:j])
            folds = {}
            for o,m in zip(objs,meshes):
                total = sum(1 for a,b in m.overlap(m) if a<b and
                            not set(o.data.polygons[a].vertices).intersection(o.data.polygons[b].vertices))
                if total:
                    folds[o.name] = total
            row["intersections"][s] = dict(digits=digit_count,palm=[len(m.overlap(palm)) for m in meshes],folds=folds)
        result.append(row)
    return result


def main():
    d.mkdir(exist_ok=True,parents=True)
    h2 = hand["h2"]
    assert sha256(h2.read_bytes()).hexdigest()=="02fefe363f6b79bb52d444fa2b56146aa2fb1dd459020d2eac8cc304873408bd"
    bpy.ops.wm.open_mainfile(filepath=str(h2),load_ui=False,use_scripts=False)
    data = {"linear":measure()}
    fit["set_face"]()
    for o in bpy.context.scene.objects:
        if o.name.startswith("Digit_"):
            a,b = [rings(k.data) for k in o.data.shape_keys.key_blocks]
            add(o,{t:mid(o,a,b,t) for t in (.25,.5,.75)})
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=False,use_scripts=False)
    data["arc"] = measure()
    for k,rows in data.items():
        print(k,rows[50],max(r["intersections"]["L"]["digits"] for r in rows),
              min(r["min_ring"] for r in rows),min(r["min_length"] for r in rows))
        print("FOLDS",max(sum(v for r in row["intersections"].values() for v in r["folds"].values()) for row in rows))
        print("FINGERS",[(r["t"],r["intersections"]["L"]["digits"]) for r in rows if r["intersections"]["L"]["digits"]])
    (d/"Arc.json").write_text(json.dumps(data,indent=2))
    summary = {}
    for label,rows in data.items():
        summary[label] = []
        for r in rows:
            sides = r["intersections"]
            summary[label].append([r["t"],round(r["min_ring"],6),round(r["min_length"],6),
                                   sum(s["digits"] for s in sides.values()),
                                   sum(sum(s["folds"].values()) for s in sides.values())])
    (d/"Arc.csv").write_text("method,fist,min_minor_ratio,min_length_ratio,digit_pairs,self_pairs\n"+
        "".join(label+","+(",".join(str(v) for v in row))+"\n" for label,rows in summary.items() for row in rows),
        encoding="ascii")


if __name__=="__main__":
    main()
