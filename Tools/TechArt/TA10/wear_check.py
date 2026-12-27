"""Evaluate the exact pre-export mesh and its sensor functions, including mixed poses."""
from pathlib import Path
import bpy,math,runpy,json
import numpy as np
from mathutils import Vector,geometry
from mathutils.bvhtree import BVHTree

state = runpy.run_path(str(Path(__file__).with_name("fit_wear.py")),run_name="probe")
b,fit,env,work,rig,obj = [state[k] for k in ("b","fit","env","work","rig","obj")]
body = obj
scene = bpy.context.scene
matrix = env["matrix"]
r = fit["ramp"]
env["sample_tracks"]()
env["c3_tracks"]()
tracks = env["tracks"]
at = env["at"]
move = env["move"]
blend = env["blend"]


def drive(strength=1.):
    pelvis = np.linalg.inv(matrix("pelvis"))
    w = {}
    for s in "lr":
        x,y,z = -(pelvis@matrix("thigh_"+s))[:3,2]
        tilt = np.clip(np.degrees(np.arctan2(-y,-z)),-50,100)
        for a in (20,40,60,80,100,-25,-50):
            key = ("Lift" if a>0 else "Back")+str(abs(a))+"_"+s.upper()
            w[key] = max(0,1-abs(tilt-a)/(20 if a>0 else 25))
        w["Spread_"+s.upper()] = np.clip((x-.085 if s=="l" else .04-x)/.43,0,1)
        if s=="l":
            w["HemDrop"] = r(tilt,42,76)*r(x,.03,.19)
            w["HemFold"] = r(tilt,86,96)
    x,y,z = (pelvis@np.array([*rig.pose.bones["hand_l"].head,1.]))[:3]*1000
    w["Pass_L"] = r(z,1200,1080)*r(y,-100,-176)*r(y,-308,-260)*r(x,275,176)
    x,y,z = -(np.linalg.inv(matrix("spine_02"))@matrix("head"))[:3,1]
    yaw,down = np.degrees(np.arctan2(x,-y)),np.degrees(np.arcsin(np.clip(-z,-1,1)))
    rig["Collar_L"] = float(strength*r(yaw,30,45)*r(down,0,18))
    rig.update_tag()
    w["CollarFront"] = max(r(down,0,15),r(abs(yaw),8,40))
    w["CollarRear"] = max(r(down,0,-12),r(abs(yaw),10,42))
    for name in [*b["pieces"],"QY_Collar"]:
        for k in obj[name].data.shape_keys.key_blocks:
            if k.name in w:
                k.value = float(strength*w[k.name])
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    t,bb = (obj[n].evaluated_get(deps).data for n in ("QY_Tail_L","QY_Belt"))
    gap = max((t.vertices[i].co-bb.vertices[j].co).length*1000 for i,j in state["pairs"])
    assert gap<.002,gap
    w["maxGap_mm"] = gap
    return {k:round(float(v),5) for k,v in w.items() if v>0}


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
                mesh.calc_loop_triangles()
                tris = [tuple(t.vertices) for t in mesh.loop_triangles]
                cache[k] = (BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],tris,all_triangles=True),mesh)
        ta,ma = cache[a]
        tb,mb = cache[b]
        points = []
        for i,j in ta.overlap(tb):
            seg = crossing([ma.vertices[k].co for k in ma.loop_triangles[i].vertices],
                           [mb.vertices[k].co for k in mb.loop_triangles[j].vertices])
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



def probe():
    pairs = [(a,"QY_Trouser_"+s) for a in ["QY_FrontFlap","QY_BackFlap","QY_Tail_L","QY_Facing_L","QY_FacingRear_L","QY_Lining_L"] for s in "LR"]
    pairs.extend([("QY_Head_H35","QY_Collar"),("QY_Tunic","QY_Belt")])
    return {k:v for k,v in visible(pairs).items() if v["segments"]}


def watch_hand():
    dep = bpy.context.evaluated_depsgraph_get()
    tree = lambda k:BVHTree.FromObject(obj[k],dep)
    hands = [tree(k) for k in ["QY_Palm_L"]+["Digit_"+i+"_L" for i in ("Thumb","Index","Middle","Ring","Pinky")]]
    result = {}
    for key in ("FrontFlap","BackFlap","Facing_L","FacingRear_L","Tail_L","Lining_L","Belt","Tunic","Trouser_L","Head_H35"):
        t = tree("QY_"+key)
        n = sum(len(h.overlap(t)) for h in hands)
        if n:
            result[key] = n
    return result



from mathutils import Matrix,Quaternion
to_bl = Matrix(((0,-.01,0,0),(-.01,0,0,0),(0,0,.01,0),(0,0,0,1)))
def ue(p):
    return Matrix.LocRotScale(Vector(p[:3]),Quaternion(p[3:]),None)

cold = json.loads((work.parent/"TrialB/compressed.json").read_bytes())
def readback(rows):
    for label,times in rows.items():
        k = label[5:]
        dur = tracks[k][0]
        poses = []
        for t in sorted(map(float,times)):
            pose = times[str(t)]
            world = {p.name:to_bl@ue(pose[p.name])@ue(cold["rest"][p.name]).inverted()@to_bl.inverted()@p.bone.matrix_local for p in rig.pose.bones}
            local = {}
            for p in rig.pose.bones:
                v = world[p.name]
                if p.parent:
                    v = p.parent.bone.matrix_local@world[p.parent.name].inverted()@v
                m = p.bone.matrix_local.inverted()@v
                local[p.name] = m.to_quaternion(),m.translation
            poses.append(local)
        assert len(poses)==round(dur*(60 if k.startswith(("Circle","FreeSide","PassSide")) else 120))+1,(label,len(poses))
        tracks[k] = dur,poses


if __name__=="__main__":
    report = {}
    cases = [(62,"RunBackStop",.15),(63,"RunBackStop",.191666667),(69,"DodgeBack",5/24),(75,"DodgeBackSettle",11/24-.28),
             (134,"DodgeRight",.13),(59,"RunBackStop",.025),(13,"Run",13/24),(29,"Run",29/24),(14,"Run",14/24),(20,"Run",20/24)]
    cases += [(113+i,"Jump",i/24) for i in range(14)]
    def sample():
        hits = {}
        for i in range(157):
            move("Run",i/120)
            drive()
            m = watch_hand()
            if m:
                hits[i] = m
        return hits
    for label in ("source","compressed","16","18"):
        if label=="compressed":
            readback({"A_QY_"+k:cold["A_QY_"+k] for k in ("Run","RunStart","RunLeft","RunRight","RunBack","RunStop")})
        elif label in ("16","18"):
            readback(json.loads((work/("Arm"+label)/"c3poses.json").read_bytes()))
        hits = sample()
        report[label] = hits
        print(label,len(hits),list(hits),flush=True)
        if label in ("16","18"):
            mixes = {}
            for other in ("RunLeft","RunRight","RunBack"):
                rows = []
                for i in range(73):
                    t = .6*i/72
                    for amount in (i/72,.5,1-i/72):
                        a = blend(at("Run",t),at(other,t),amount)
                        for n,(q,p) in a.items():
                            rig.pose.bones[n].rotation_quaternion = q
                            rig.pose.bones[n].location = p
                        fit["set_face"](0,0,0,.58,.58)
                        w = drive()
                        assert all(0<=v<=1 for v in w.values())
                        m = watch_hand()
                        if m:
                            rows.append([i,round(amount,4),m])
                mixes[other] = rows
                print(label,other,len(rows),rows[:1],flush=True)
            report["mix"+label] = mixes
        (work/"arms.json").write_text(json.dumps(report,indent=1))
    for frame,name,t in cases:
        move(name,t)
        row = {}
        for on in (0,1):
            w = drive(on)
            if on:
                row["w"] = w
            row[("off","on")[on]] = probe()
        report[frame] = row
        print(frame,name,t,[(k,v["segments"],v.get("player")) for k,v in row["on"].items()],flush=True)
    (work/"hem.json").write_text(json.dumps(report,indent=1))
    print("WEAR METRICS PASS")
