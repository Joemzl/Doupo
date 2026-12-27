"""FitA_v01 diagnostic anchors from UE poses and the transferred point masks, cm."""
import csv
import json
from mathutils import Vector
import numpy as np


def tracks(ctx,folder):
    ref = ctx["ref"]
    poses = ctx["packed"]
    inv = ctx["inverse"]
    probes = ctx["points"]
    parts = {}
    for key,verts in probes.items():
        p = np.array([list(v) for v,delta,w in verts])
        d = np.array([list(delta) for v,delta,w in verts])
        weights = {bone:np.array([w.get(bone,0.) for v,delta,w in verts])[:,None]
                   for bone in set(k for v,delta,w in verts for k in w)}
        parts[key] = (p,d,weights)

    def at(key,pose,flex=0):
        p,d,groups = parts[key]
        points = p+d*flex
        out = np.zeros_like(p)
        for k,w in groups.items():
            m = np.array(pose[k] @ inv[k])
            out += w*(points@m[:3,:3].T+m[:3,3])
        return out

    def front(pts):
        edge = pts[:,0].max()
        band = pts[pts[:,0]>=edge-2]
        return [edge,band[:,1].mean(),(band[:,2].min()+band[:,2].max())/2]

    # A surface patch on the inner palm. Exclude all moving digit vertices.
    p,d,_ = parts["hand_r"]
    palm = (np.linalg.norm(d,axis=1)<1.e-6)&(p[:,2]>86.2)&(p[:,2]<89.6)&(abs(p[:,0]-2.2)<1.4)
    palm &= p[:,1]<=np.quantile(p[palm,1],.2)
    assert palm.sum()>5
    anchors = dict(FistFace_L="hand_l",FistFace_R="hand_r",Palm_R="hand_r",
                   Sole_L="foot_l",Sole_R="foot_r",Ball_L="ball_l",Ball_R="ball_r")
    def row(pose):
        r = {key:front(at(bone,pose,1.)) for key,bone in list(anchors.items())[:2]}
        r["Palm_R"] = at("hand_r",pose)[palm].mean(axis=0)
        for s in "LR":
            sole = at("sole_"+s.lower(),pose)
            floor = sole[:,2].min()
            patch = sole[sole[:,2]<=floor+.2]
            r["Sole_"+s] = [*patch[:,:2].mean(axis=0),floor]
            r["Ball_"+s] = pose["ball_"+s.lower()].translation
        return r
    data = dict(space="UE component cm / unblended clip, Fist closed, Palm open",bones=anchors,
                palm_vertices=int(palm.sum()),events={},samples={})
    with (folder/"tracks.csv").open("w",newline="",encoding="ascii") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["sequence","source_s"]+[k+"_"+axis for k in anchors for axis in "xyz"])
        for clip,spec in ref["clips"].items():
            samples = sorted({round(spec["seconds"]*j/spec["steps"],9) for j in range(spec["steps"]+1)}
                             |({round(spec["contact"],9)} if spec["contact"]>=0 else set()))
            data["samples"][clip] = len(samples)
            for t in samples:
                pose = ctx["pose"](poses,clip[5:],t)
                values = row(pose)
                writer.writerow([clip,t]+[round(float(v),4) for k in anchors for v in values[k]])
                if abs(t-spec["contact"])<1.e-6 or (t==0 and clip=="A_QY_Idle"):
                    event = {}
                    for key,b in anchors.items():
                        event[key] = dict(component_cm=[float(v) for v in values[key]],
                                          bone_cm=list(pose[b].inverted() @ Vector(values[key])))
                    data["events"][clip] = dict(t=t,points=event)
    assert len(data["samples"])==45
    (folder/"anchors.json").write_text(json.dumps(data,indent=2,allow_nan=False))
    print("TA10 TRAJECTORIES",sum(data["samples"].values()))
