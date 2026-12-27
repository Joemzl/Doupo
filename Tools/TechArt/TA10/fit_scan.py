"""30Hz exposed-mesh original geometry intersections. Not a gameplay collision test."""
import bpy,os,runpy,json,math
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
os.environ["TA10_TAKE"]="C2"
test = runpy.run_path(str(here/"fit_test.py"))
fit = test["fit"]
d = fit["DIR"]
batch = runpy.run_path(str(here/"batch.py"))
bpy.ops.wm.open_mainfile(filepath=str(fit["OUT"]),load_ui=False,use_scripts=False)
sc = bpy.context.scene
rig = bpy.data.objects["Armature"]
ad = rig.animation_data_create()
acts = {}
for path,sha,labels in batch["sources"]:
    assert batch["digest"](path)==sha
    with bpy.data.libraries.load(str(path),link=False) as (_,lib):
        lib.actions = ["A_QY_"+k for k in labels.split()]
    acts.update({a.name[5:]:a for a in lib.actions})
assert len(acts)==30
pairs = [("Head_H35","Collar"),("Ring","Head_H35"),("Ring","Tunic"),("Ring","Neck"),("Tail_L","Trouser_L")]
for side in "LR":
    pairs.extend((a+"_"+side,b) for a,b in (("Cuff","Tunic"),("Palm","Head_H35"),("Palm","Ring"),("Sleeve","Tunic")))
    pairs.extend((a,"Trouser_"+side) for a in ("FrontFlap","BackFlap"))


def apply(a,t):
    ad.action = a
    ad.action_slot = a.slots[0]
    f = 1+60*min(a["duration_s"],max(0,t))
    sc.frame_set(int(f),subframe=f%1)


def counts():
    dep = bpy.context.evaluated_depsgraph_get()
    cache = {k:BVHTree.FromObject(bpy.data.objects["QY_"+k],dep) for k in set(sum(([a,b] for a,b in pairs),[]))}
    return {a+"/"+b:len(cache[a].overlap(cache[b])) for a,b in pairs}


out = {}
for name,a in acts.items():
    dur = a["duration_s"]
    hit = a.get("contact_s",-1)
    samples = sorted({j/30 for j in range(math.ceil(dur*30))}|{dur}|({hit} if hit>=0 else set()))
    rows = []
    for t in samples:
        apply(a,t)
        if name.startswith("Air"):
            upper = {p.name:p.matrix_basis.copy() for p in rig.pose.bones if p.name.startswith(("spine_","clavicle_","upperarm_","lowerarm_","hand_")) or p.name in ("neck","head")}
            moment = t+.15
            apply(acts["Jump"] if moment<.55 else acts["Land"],moment if moment<.55 else moment-.55)
            ad.action = None
            for bone,m in upper.items():
                rig.pose.bones[bone].matrix_basis = m
        w = 1 if "Punch" in name or "Burst" in name else 0 if "Pull" in name else .35
        fit["set_face"](0,0,0,w,w)
        rows.append((t,counts()))
    info = {}
    for tag in rows[0][1]:
        hits = [(t,r[tag]) for t,r in rows if r[tag]]
        if hits:
            moment,n = max(hits,key=lambda row:row[1])
            info[tag] = [len(hits),round(moment,6),n]
    out[name] = dict(samples=len(rows),hits=info)
    print(name,len(rows),flush=True)
(d/"motion_checks.json").write_text(json.dumps(out,indent=2))
print("FIT SCAN PASS")
