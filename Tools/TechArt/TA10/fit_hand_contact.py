"""Compare the two actual FitA hand sets in the same poses. Independent of earlier proxies."""
from pathlib import Path
import json, runpy, os, math
from hashlib import sha256
import bpy
import numpy as np
from mathutils import Vector

here = Path(__file__).resolve().parent
os.environ.update(TA10_TAKE="C2",TA10_FIT="1",TA10_SHORT="1")
batch = runpy.run_path(str(here/"batch.py"))
base = runpy.run_path(str(here/"fit_mesh.py"))
fit = runpy.run_path(str(here/"fit_bind.py"))
d = fit["DIR"].parent/"HandAudit"
h2 = base["FILE"].with_name("QY_01_FitA_Hand02.blend")


def measure(path,post):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    rig = bpy.data.objects["Armature"]
    ad = rig.animation_data_create()
    tracks = {}
    for source,h,labels in batch["sources"]:
        names = ["A_QY_"+k for k in labels.split() if k.startswith(("Close","Punch","Pull","Burst"))]
        if not names:
            continue
        assert batch["digest"](source)==h
        with bpy.data.libraries.load(str(source),link=False) as (_,lib):
            lib.actions = names[:]
        for a in lib.actions:
            ad.action = a
            ad.action_slot = a.slots[0]
            spec = batch["plan"]["clips"][a.name]
            n = spec["samples"]-1
            dtime = spec["duration_s"]
            f = spec["contact_s"]/dtime*n
            arrays = []
            for i in (math.floor(f),math.ceil(f)):
                frame = 1+i*60*dtime/n
                sc.frame_set(int(frame),subframe=frame%1)
                arrays.append({b.name:(b.rotation_quaternion.copy(),b.location.copy()) for b in rig.pose.bones})
            tracks[a.name[5:]] = blend(*arrays,f%1)
    ad.action = None
    assert len(tracks)==20
    out = {}
    for i in range(1,6):
        name = "Punch"+str(i) if i<=3 else "Pull" if i==4 else "Burst"
        side = "L" if i in (1,3) else "R"
        for distance in ([None,66,74,82,89,95,100,108,110,112] if i<=3 else [None]):
            motion = tracks[name].copy()
            if distance:
                a = max(k for k in batch["spec"]["nodes_cm"] if k<=distance)
                b = min(k for k in batch["spec"]["nodes_cm"] if k>=distance)
                pose = blend(tracks[f"Close{i}_{a:03}"],tracks[f"Close{i}_{b:03}"],(distance-a)/(b-a) if a!=b else 0.)
                for k,v in pose.items():
                    if k.startswith(("spine","clavicle","upperarm","lowerarm","hand","head","neck")):
                        motion[k] = v
            for k,(q,t) in motion.items():
                rig.pose.bones[k].rotation_quaternion = q
                rig.pose.bones[k].location = t
            flex = 0 if i==4 else 1
            fit["set_face"](0,0,0,flex,flex)
            dep = bpy.context.evaluated_depsgraph_get()
            def pts(key):
                obj = bpy.data.objects[key+"_"+side].evaluated_get(dep)
                return np.array([(-v.co.y*100,-v.co.x*100,v.co.z*100) for v in obj.data.vertices])
            palm = pts("QY_Palm")
            fingers = [pts("Digit_"+k) for k in ("Index","Middle","Ring","Pinky","Thumb")]
            hand = np.concatenate([palm,*fingers])
            bound = hand[:,0].max()
            band = hand[hand[:,0]>=bound-2.]
            rays = []
            for x,y,z in hand:
                point = post.ray_cast(Vector((-60,y,z)),Vector((1,0,0)),120)[0]
                if point is not None:
                    rays.append(x-point.x)
            contact = max(rays) if rays else None
            q = motion["hand_"+side.lower()][0]
            out[name+("_"+str(distance) if distance else "")] = dict(
                hand_cm=[bound,band[:,1].mean(),band[:,2].min(),band[:,2].max()],
                palm_cm=palm[:,0].max(),thumb_tip_cm=fingers[-1][-14:].mean(axis=0).tolist(),
                distance_cm=contact,gap_cm=distance-contact if distance and contact else None,
                wrist_deg=math.degrees(2*math.acos(min(1,abs(q.w)))))
    return out


def blend(a,b,w):
    return {k:(q.slerp(b[k][0],w),t.lerp(b[k][1],w)) for k,(q,t) in a.items()}


if __name__=="__main__":
    assert sha256(h2.read_bytes()).hexdigest()=="02fefe363f6b79bb52d444fa2b56146aa2fb1dd459020d2eac8cc304873408bd"
    d.mkdir(parents=True,exist_ok=True)
    if not (d/"UE03.glb").exists():
        import shutil
        shutil.copyfile(base["BASE"].parent/"ENV-03/SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE03/SM_TrainingTarget.glb",d/"UE03.glb")
    _,post = runpy.run_path(str(here/"fit_short.py"))["post_bvh"]({"OUT":d,"BASE":base["BASE"]},True)
    out = {k:measure(src,post) for k,src in (("v01",base["FILE"]),("Hand02",h2))}
    for k,rows in out.items():
        print(k,[(n,[round(x,3) for x in r["hand_cm"]]) for n,r in rows.items() if "_" not in n])
        gaps = [r["gap_cm"] for r in rows.values() if r["gap_cm"] is not None]
        print("GAPS",min(gaps),max(gaps))
    (d/"Hand02_contact.json").write_text(json.dumps(out,indent=2))
    print("HAND02 CONTACT PASS")
