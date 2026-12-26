"""Blender -- <ANIM-02 Travel/pelvis.json>. Reads UE cold-reload data only."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import sys
from mathutils import Vector, Quaternion

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/"travel_check.py"))
root = api["OUT"]
run = api["RUN"]
axes = api["AXES"]
bones = api["BONES"]
blend = api["blend"]


def read(name):
    return json.loads((root/(name+".json")).read_text(encoding="utf8"))


def rotation_gap(a,b):
    x,y = Quaternion(a[3:]), Quaternion(b[3:])
    return math.degrees(2*math.atan2(min((x-y).magnitude,(x+y).magnitude),
                                     max((x-y).magnitude,(x+y).magnitude))) * 2


def compare(a,b):
    rows = [(p[k],q[k]) for p,q in zip(a,b) for k in bones]
    return dict(cm=round(max(math.dist(x[:3],y[:3]) for x,y in rows),6),
                deg=round(max(rotation_gap(x,y) for x,y in rows),6))


def offset(table,w,i):
    def at(j):
        c0,c1,c2 = map(Vector,table[j%36])
        t = w-.5
        return (c0+c1*t+c2*(t*t))*(w*(1-w))
    return at(i//2).lerp(at(i//2+1),.5*(i%2))


def support(rows,axis,correction):
    # Right F1..7, left F19..25. Closed frame 37 starts the next right stance.
    results = {}
    for side,start in (("r",0),("l",36)):
        points = [(rows[i]["foot_"+side].translation+correction[i]).xy
                  for i in range(start,start+13)]
        delta = [p-points[0] for p in points]
        error = [(d+axis*(5*j)).length for j,d in enumerate(delta)]
        results[side] = dict(max_cm=round(max(error),5),
                             delta_xy_cm=[round(v,4) for v in delta[-1]])
    return results


def main():
    table = Path(sys.argv[sys.argv.index("--")+1])
    correction = json.loads(table.read_text(encoding="utf8"))
    assert correction["period"] == .6 and correction["fps"] == 60
    zero = [Vector((0,0,0)) for i in range(73)]
    ref = read("reference")
    assert not ref["probe"] and ref["travel"]
    raw, packed = read("raw"),read("compressed")
    rest = read("travel_rest")
    assert set(rest)==set(bones)
    # Bone origins in UE space, cm. Raw FBX error is independently checked in ue_build.
    rest_error = max(math.dist(rest[k][:3],(-100*y,-100*x,100*z))
                     for k,(_, (x,y,z),_) in bones.items())
    assert rest_error<.05, rest_error
    stats = dict(source_sha256=ref["input_sha256"], rest_peak_cm=rest_error,
                 table_sha256=hashlib.sha256(table.read_bytes()).hexdigest(),
                 axes={}, blends={}, component=read("component"), playback=read("played"))
    motion = {}
    for label,axis in axes.items():
        name = run+label
        a,b = raw[name],packed[name]
        assert len(a)==len(b)==73
        rows = list(api["samples"](b))
        motion[label] = rows
        loop = compare(b[:1],b[-1:])
        err = compare(a,b)
        stance = support(rows,Vector(axis),zero)
        print("QY",name,loop,err,stance)
        assert loop["cm"]<.05 and loop["deg"]<.1
        assert all(f["max_cm"]<1 for f in stance.values())
        stats["axes"][name]=dict(compressed_loop=loop, raw_to_compressed=err,
                                 stance=stance, source_to_raw=read("verified")["animations"].get(name))
    for a in ("","Back"):
        for b in ("Left","Right"):
            pair = (a or "Forward")+"_"+b
            coeffs = correction["pairs"][pair]
            assert len(coeffs)==36
            stats["blends"][pair]={}
            for j in range(1,8):
                w = j/8
                heading = Vector(axes[a]).lerp(Vector(axes[b]),w).normalized()
                rows = [blend(x,y,w) for x,y in zip(motion[a],motion[b])]
                fixes = [offset(coeffs,w,i) for i in range(73)]
                def peak(deltas):
                    return max(f["max_cm"] for f in support(rows,heading,deltas).values())
                stats["blends"][pair][str(w)] = dict(direct_cm=peak(zero),
                    estimated_cm=peak(fixes),offset_cm=round(max(v.length for v in fixes),4))
            print("QY",pair,stats["blends"][pair]["0.5"])
    for key in ["direct_cm","estimated_cm","offset_cm"]:
        print("QY peak",key,max(v[key] for group in stats["blends"].values() for v in group.values()))
    (root/"support.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()
