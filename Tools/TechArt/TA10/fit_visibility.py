"""Measure external visibility at actual triangle intersection segments on the skinned FitA."""
from pathlib import Path
from mathutils import Vector,geometry
from mathutils.bvhtree import BVHTree
import bpy,runpy,json
import numpy as np

test = runpy.run_path(str(Path(__file__).with_name("fit_test.py")))
fit = test["fit"]
ramp = fit["ramp"]
d = fit["DIR"]
bpy.ops.wm.open_mainfile(filepath=str(fit["OUT"]),load_ui=False,use_scripts=False)
scene = bpy.context.scene
body = bpy.data.objects
head,collar = body["QY_Head_H35"],body["QY_Collar"]


def crossing(left,right):
    coords = []
    for source,target in ((left,right),(right,left)):
        for a,b in zip(source,source[1:]+source[:1]):
            p = geometry.intersect_ray_tri(*target,b-a,a,True)
            if p is not None and (p-a).length<=(b-a).length+1.e-6:
                coords.append(p)
    return sum(coords,Vector())/len(coords) if coords else None


def visible(pairs):
    dep = bpy.context.evaluated_depsgraph_get()
    cache = {}
    rows = {}
    for a,b in pairs:
        for k in (a,b):
            if k not in cache:
                mesh = body[k].evaluated_get(dep).data
                cache[k] = (BVHTree.FromObject(body[k],dep),mesh)
        ta,ma = cache[a]
        tb,mb = cache[b]
        points = []
        for i,j in ta.overlap(tb):
            seg = crossing([ma.vertices[k].co for k in ma.polygons[i].vertices],
                           [mb.vertices[k].co for k in mb.polygons[j].vertices])
            if seg is not None:
                points.append(seg)
        row = dict(segments=len(points))
        rows[a+"/"+b] = row
        if not points:
            continue
        row["box_mm"] = [[round(f(v)*1000,2) for v in zip(*points)] for f in (min,max)]
        for label,axis in dict(front=(0,-1,.02),left=(1,0,.08),quarter=(1,-1,.15),
                               right=(-1,0,.08),player=(.36,1,.22),rear=(0,1,.05)).items():
            v = Vector(axis).normalized()
            hits = 0
            for p in points:
                blocked = scene.ray_cast(dep,p+v*.0001,v,distance=3)[0]
                hits += int(not blocked)
            row[label] = hits
    return rows


result = {}
digits = ["Digit_"+k+"_L" for k in ("Index","Middle","Ring","Pinky","Thumb")]
hand = [(k,b) for i,k in enumerate(digits) for b in digits[:i]]+[(k,"QY_Palm_L") for k in digits]
cloth = [("QY_"+k,"QY_Trouser_L") for k in ("FrontFlap","BackFlap","Tail_L")]
neck = [(head.name,collar.name)]
for key in ("rest","left","left_down","down","stress","half","full","knee"):
    test["pose"](**test["CASES"][key])
    result[key] = visible(hand if key in ("half","full") else cloth if key=="knee" else neck+cloth+hand if key=="rest" else neck)
    print(key,[(k,row["segments"],row.get("left"),row.get("player")) for k,row in result[key].items() if row["segments"]],flush=True)


def check(yaw,pitch,shrug=0):
    test["pose"](yaw,pitch,shrug)
    dep = bpy.context.evaluated_depsgraph_get()
    return len(BVHTree.FromObject(head,dep).overlap(BVHTree.FromObject(collar,dep)))


def lower():
    collar.shape_key_add(name="Basis")
    key = collar.shape_key_add(name="Study",from_mix=False)
    for v in key.data:
        x,y,z = v.co
        v.co.z -= .012*ramp(z,1.415,1.457)*ramp(y,-.012,-.048)*ramp(abs(x),.022,.048)
    return key


def adapt():
    groups = head.vertex_groups
    for v in head.data.vertices:
        x,y,z = v.co
        h = max(ramp(z,1.466,1.515),ramp(np.hypot(x,y+.004),.055,.072))
        t = ramp(z,1.387,1.444)
        for name,w in (("head",h),("neck",t*(1-h)),("spine_02",(1-t)*(1-h))):
            groups[name].add([v.index],float(w),"REPLACE")
    head.data.update()


key = lower()
angles = [(a,b,0) for a in (-45,-38,-30,-20,0,20,30,38,45) for b in (-20,0,10,15,20)]
angles.extend([(a,b,12) for a in (-45,0,45) for b in (0,20)])
result["poses_yaw_down_shrug"] = angles
result["sweep"] = {}
for mode in ("baseline","neck","both","local"):
    if mode=="neck":
        adapt()
    if mode=="local":
        for v,base in zip(key.data,collar.data.vertices):
            if base.co.x<0:
                v.co = base.co
    counts = []
    for a,b,c in angles:
        key.value = max(0,b/20)*min(1,abs(a)/35) if mode=="both" else 0
        if mode=="local":
            key.value = ramp(a,30,45)*ramp(b,0,18)
        count = check(a,b,c)
        if count:
            counts.append([a,b,c,count])
    print(mode,len(angles),counts,flush=True)
    result["sweep"][mode] = counts
(d/"visibility.json").write_text(json.dumps(result,indent=2))
