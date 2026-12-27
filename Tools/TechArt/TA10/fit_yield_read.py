"""Compare Yield replacement chains to cold UE samples, including palm wrist skinning."""
import json,runpy,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Quaternion,Matrix,Vector

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/"fit_arc_read.py"),run_name="yield66")
work,read,chain,src,hands = [api[k] for k in ("work","read","chain","src","hands")]
folder = work/"Yield66"
doc = read(src/"yield.json","7c38385aeeefba160e46295a27fd97baf027f5b92eeb351e949e16ed37fcfdba")
meta = read(folder/"c3.json")
assert doc["source"]==meta["source"]
chain["tracks"].update(doc["replace"])
frames = read(work/"compressed.json")
added = read(folder/"c3poses.json")
assert set(added)=={"A_QY_"+k for k in doc["replace"]}==set(meta["packages"])
frames.update(added)


def source_pose(i,x):
    lo,hi = (chain["tracks"][f"Arc{i}_{n:03}"] for n in (66,79))
    t = (x-66)/13
    pose = {"root":Matrix.Identity(4)}
    bind = {"root":Vector()}
    for k,parent,p,a,b in zip(chain["order"],chain["parent"],chain["bind"],lo,hi):
        if k=="pelvis":
            a = b = chain["tracks"]["Punch"+str(i)][0]
        bind[k] = Vector(p)
        q = Quaternion([a[3],*a[:3]]).slerp(Quaternion([b[3],*b[:3]]),t)
        pose[k] = pose[parent]@Matrix.LocRotScale(bind[k]-bind[parent]+Vector(a[4:]).lerp(Vector(b[4:]),t),q,None)
    for k in pose:
        if k!="root":
            pose[k] = pose[k]@Quaternion(chain["ref_wxyz"][k][3:]).to_matrix().to_4x4()
    side = "hand_r" if i==2 else "hand_l"
    pts = {}
    for k,g in hands[side].items():
        p = api["transform"](g["vertices"],pose[side])
        for j,bone,w,*v in g.get("other_weights",[]):
            p[j] += w*(api["transform"](v,pose[bone])-p[j])
        pts[k] = p
    return pts


def elbow(p):
    return math.degrees(Vector(p[1]-p[0]).angle(Vector(p[2]-p[1])))


rows = []
for i in (1,2,3):
    for x in (66,68,70,72.5,75.4,77,79):
        ref = source_pose(i,x)
        pts,p = api["evaluate"](frames,i,x,False)
        peak = max(api["peak"](ref[k],v) for k,v in pts.items())
        assert peak<.05,(i,x,peak)
        hit = api["test"](i,pts,x)
        rows.append(dict(i=i,d=x,err_cm=peak,reach=max(v[:,0].max() for v in pts.values()),
                         elbow=elbow(p),parts=hit,pass_surface=("Palm" in hit or len(hit)>=2)))
    print(rows[-7],rows[-4])
meta["inputs"] = api["hashes"]
meta["samples"] = rows
meta["elbow_peak"] = {}
for clip,track in added.items():
    s = "_r" if "Arc2" in clip else "_l"
    v = {t:elbow(np.array([pose[k+s][:3] for k in ("upperarm","lowerarm","hand")])) for t,pose in track.items()}
    meta["elbow_peak"][clip] = max(v.values()),max(v,key=v.get)
print("elbow",meta["elbow_peak"],"max delta",max(r["err_cm"] for r in rows))
(folder/"YieldProof.json").write_text(json.dumps(meta,indent=2))
