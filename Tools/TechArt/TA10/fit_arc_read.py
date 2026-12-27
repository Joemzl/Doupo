"""UE cold pose x c208bd5 hand surfaces x 3197d33 structural target, offline."""
import json, math, csv, hashlib
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

base = Path(__file__).resolve().parents[3]
work = base/"Saved/TA10/TrialB"
qy = Path("SourceArt/Characters/XiaoYan/Teen/QingYi")
ue = base/qy/"Rig/TA10/UE"
src = base.parent/"ANIM-03"/qy/"Animation/ANIM03/Arc"
hashes = {}


def read(file,h=None):
    blob = file.read_bytes()
    if h:
        hashes[file.name] = hashlib.sha256(blob).hexdigest()
        assert hashes[file.name]==h
    return json.loads(blob)


hands = read(ue/"Hand02_closed.json","58184bbb6109595eb696713d49ec08ce1617a9a07a8c39dee38d5bb6b8757213")["hands"]
target = read(base.parent/"ENV-03/Handoff/ENV03/C3/SM_TrainingTarget.json","3ff46ad0c082faab575310b06065824a33a0fde848523c3e816a3f9806f56f93")
chain = read(src/"chain.json","39c65d100d4ef4e59c0403e296e5d27f726353cd2acddfee3cdffc2242c3e6e5")
cases = read(src/"readback.json","2f8911c10920742b81b47fbaf735660509ca5a9195f66747b216f28a9f50d89c")
fixed = read(src/"fixed.json",chain["sources"]["fixed.json"])
cold = read(work/"reload.json")
old = read(ue/"ue_short.json")["packages"]
assert len(old)==52 and all(cold["packages"][k]==v for k,v in old.items())
new = {k:v for k,v in cold["packages"].items() if k not in old}
assert len(new)==27 and set(new)==set(fixed["clips"])
frames = {label:read(work/(label+".json")) for label in (("compressed",) if __name__=="yield66" else ("raw","compressed"))}
for k,v in chain["ref_wxyz"].items():
    assert np.allclose(v,frames["compressed"]["rest"][k])
surfaces = {k:BVHTree.FromPolygons(part["vertices_cm"],part["triangles"],all_triangles=True)
            for k,part in target["parts"].items() if part["structural"]}
assert sum(len(target["parts"][k]["triangles"]) for k in surfaces)==4792


def m(row):
    return Matrix.LocRotScale(Vector(row[:3]),Quaternion(row[3:]),None)


def lerp(a,b,t):
    return Matrix.LocRotScale(a.translation.lerp(b.translation,t),a.to_quaternion().slerp(b.to_quaternion(),t),None)


def transform(p,t):
    return np.asarray(p)@np.array(t.to_3x3()).T+np.array(t.translation)


def evaluate(data,i,x,air):
    h = chain["hit_s"][i-1]
    side = "_r" if i==2 else "_l"
    def sample(name,t):
        rows = data["A_QY_"+name]
        u = sorted((float(k),k) for k in rows)
        t = max(0,min(t,u[-1][0]))
        a,v = max(j for j in u if j[0]<=t)
        b,w = min(j for j in u if j[0]>=t)
        return {k:lerp(m(rows[v][k]),m(rows[w][k]),(t-a)/(b-a)) if a!=b else m(rows[v][k]) for k in rows[v]}
    if air:
        t = x+h
        y = t-.55
        if y<0:
            pelvis = sample("Jump",t)["pelvis"]
        else:
            w = min(1,max(0,(y-.10)/.10))
            pelvis = lerp(sample("Land",y)["pelvis"],sample("Idle",y)["pelvis"],w*w*(3-2*w))
        a = z = sample("AirPunch"+str(i),h)
        weight = 0.
    else:
        d = max(66,min(108,x))
        lo,hi = next((a,b) for a,b in zip(chain["nodes"],chain["nodes"][1:]) if d<=b)
        weight = (d-lo)/(hi-lo)
        pelvis = sample("Punch"+str(i),h)["pelvis"]
        a,z = [sample(f"Arc{i}_{node:03}",h) for node in (lo,hi)]
    world = {"pelvis":pelvis}
    for key,parent in zip(chain["order"][1:],chain["parent"][1:]):
        world[key] = world[parent]@lerp(a[parent].inverted()@a[key],z[parent].inverted()@z[key],weight)
    hand = "hand"+side
    pts = {}
    for k in ("Palm","Index","Middle","Pinky","Ring","Thumb"):
        g = hands[hand][k]
        p = transform(g["vertices"],world[hand])
        for j,b,w,*v in g.get("other_weights",[]):
            p[j] += w*(transform(v,world[b])-p[j])
        pts[k] = p
    joints = np.array([world[k+side].translation for k in ("upperarm","lowerarm","hand")])
    return pts,joints


def test(i,pts,x,y=0,angle=0,z=0):
    side = "hand_r" if i==2 else "hand_l"
    c,s = math.cos(math.radians(angle)),math.sin(math.radians(angle))
    hits = {}
    for label,p in pts.items():
        v = np.column_stack((p[:,1]-y,x-p[:,0],p[:,2]+z))@np.array([[c,-s,0],[s,c,0],[0,0,1]])
        tree = BVHTree.FromPolygons(v.tolist(),hands[side][label]["triangles"],all_triangles=True)
        names = [k for k,other in surfaces.items() if tree.overlap(other)]
        if names:
            hits[label] = names
    return hits


def peak(a,b):
    return float(np.linalg.norm(a-b,axis=1).max())


if __name__=="__main__":
    metrics = []
    for row in cases:
        i,x,air = row["i"],row["x"],row["k"]=="air"
        raw,packed = [evaluate(data,i,x,air) for data in frames.values()]
        p,q = np.vstack(list(raw[0].values())),np.vstack(list(packed[0].values()))
        joint,probe = peak(packed[1],row["joints"]),peak(q[::87],row["probes"])
        u = min(1,(x+chain["hit_s"][i-1])/.55)
        lift = 360*u*(1-u) if air else 0
        hits = test(i,packed[0],108 if air else x,z=lift)
        metrics.append(dict(k=row["k"],i=i,x=x,joint=joint,probe=probe,compression=peak(p,q),
                            reach=float(q[:,0].max()),source=row["band"][0],foot=lift,hits=hits,
                            contact="Palm" in hits or len(hits)>=2))
    for k in ("ground","air"):
        print(k,[(v,max(r[v] for r in metrics if r["k"]==k)) for v in ("joint","probe","compression")])
    print([r for r in metrics if r["x"]==87])
    assert max(r["probe"] for r in metrics if r["k"]=="ground")<.5
    result = dict(inputs=hashes,engine=cold["engine"],unchanged=len(old),packages=new,
                  clips={k:cold["animations"][k] for k in new},cases=metrics,
                  commandlet=read(work/"ue_arc.json")["commandlet_nullrhi"])
    (work/"ArcProof.json").write_text(json.dumps(result,indent=2,allow_nan=False))
