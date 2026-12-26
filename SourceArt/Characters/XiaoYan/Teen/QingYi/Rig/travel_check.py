"""Blender background. Evaluate UE component-space samples and local-space blends."""
import json
import math
from pathlib import Path
import runpy

from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[5]/"Saved/TA09"
BONES = runpy.run_path(str(HERE/"rig.py"))["BONES"]
RUN = "A_QY_Run"
AXES = {"":(1,0), "Left":(0,-1), "Right":(0,1), "Back":(-1,0)}


def samples(rows):
    assert len(rows) == 37
    for row in rows:
        assert set(row) == set(BONES)
        yield {k:Matrix.LocRotScale(Vector(v[:3]),Quaternion(v[3:]),None) for k,v in row.items()}


def blend(a, b, weight):
    # Same cycle phase. Reconstruct local transforms before interpolating.
    result = {}
    for k,(parent,_,_) in BONES.items():
        x,y = a[k],b[k]
        if parent:
            x,y = a[parent].inverted() @ x, b[parent].inverted() @ y
        p = x.translation.lerp(y.translation,weight)
        q = x.to_quaternion().slerp(y.to_quaternion(),weight)
        local = Matrix.LocRotScale(p,q,None)
        result[k] = result[parent] @ local if parent else local
    return result


def analyze(rows, direction):
    axis = Vector(direction).normalized()
    first,last = rows[0],rows[-1]
    gap = max((first[k].translation-last[k].translation).length for k in BONES)
    angle = max(math.degrees(first[k].to_quaternion().rotation_difference(
        last[k].to_quaternion()).angle) for k in BONES)
    stats = dict(loop_cm=round(gap,5),loop_deg=round(angle,4),feet={})
    for side in ("l","r"):
        # Low ankle AND toe relative to QY_01 rest. This is a support proxy, not sole contact.
        ankles = [row["foot_"+side].translation for row in rows]
        toes = [row["ball_"+side].translation for row in rows]
        low = [a.z<=9.8 and t.z<=4.4 for a,t in zip(ankles,toes)]
        indices = [i for i in range(36) if low[i] and low[i+1]]
        delta = [(ankles[i+1]-ankles[i]).xy for i in indices]
        stats["feet"][side] = dict(
            intervals=indices, min_ankle_cm=round(min(p.z for p in ankles),3),
            counter_motion=bool(delta) and all(d.dot(axis)<0 for d in delta),
            max_residual_cm_per_step=round(max((d+axis*10).length for d in delta),3) if delta else None)
    return stats


def main():
    ref = json.loads((OUT/"reference.json").read_text(encoding="utf8"))
    assert ref["travel"]
    poses = json.loads((OUT/"travel_poses.json").read_text(encoding="utf8"))
    probe = ref["probe"]
    variants = ["","Probe"] if probe else list(AXES)
    seq = {k:list(samples(poses["TA09_RunProbe" if k=="Probe" else RUN+k])) for k in variants}
    axes = dict(AXES,Probe=(1,0))
    results = {k or "Forward":analyze(seq[k],axes[k]) for k in variants}
    if probe:
        negative = analyze(seq["Probe"],(-1,0))
        assert not any(f["counter_motion"] for f in negative["feet"].values())
    pairs = [("","Probe")] if probe else [(a,b) for a in ("","Back") for b in ("Left","Right")]
    for a,b in pairs:
        for w in (.25,.5,.75):
            rows = [blend(x,y,w) for x,y in zip(seq[a],seq[b])]
            heading = Vector(axes[a]).lerp(Vector(axes[b]),w)
            results[f"{a or 'Forward'}+{b}@{w}"] = analyze(rows,heading)
    warnings = []
    for name,item in results.items():
        if item["loop_cm"]>.05 or item["loop_deg"]>.1:
            warnings.append(name+" loop")
        for side,foot in item["feet"].items():
            if not foot["counter_motion"] or foot["max_residual_cm_per_step"]>1:
                warnings.append(name+" "+side+" support")
    report = dict(probe=probe,results=results,review=warnings)
    (OUT/"travel_check.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("QY support",results["Forward"],"review",warnings)
    if probe:
        assert not warnings


if __name__ == "__main__":
    main()
