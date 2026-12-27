"""In-memory seam variants only. Keep the 307af89 mesh and the 18 degree tracks untouched."""
from pathlib import Path
import csv,runpy,json,bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from hashlib import sha256

data = runpy.run_path(str(Path(__file__).with_name("wear_check.py")),run_name="test_only")
state,work,cold,readback,drive,move,obj,watch = [data[k] for k in ("state","work","cold","readback","drive","move","obj","watch_hand")]
readback({"A_QY_"+k:cold["A_QY_"+k] for k in ("RunStop","RunBackStop")})
readback(json.loads((work/"Arm18/c3poses.json").read_bytes()))
source = state["source"]/"Assembly/PreflightB/falloff.csv"
assert sha256(source.read_bytes()).hexdigest()=="f632df3511b7fa355c2a3ee4189d5a4d876c21e48bdb8b9d700fe261dcd743af"
orig = state["parts"]["Tail_L"][2]
fade = np.ones((len(orig),1))
for row in csv.DictReader(source.read_text().splitlines()):
    fade[int(row["id"])] = float(row["w24"])
print("fade",int((fade<1.).sum()),flush=True)
tail = obj["QY_Tail_L"]
edges = np.array([e.vertices[:] for e in tail.data.edges])
def lengths(p):
    return np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)
rest = lengths(orig)
assert rest.min()>0
def patch(mode):
    if mode=="sent":
        return
    for k in tail.data.shape_keys.key_blocks:
        p = state["arr"](k.data,"co",3).astype(float)*1000
        if mode=="soft":
            p = orig+fade*(p-orig)
        elif k.name in ("Lift60_L","Lift80_L"):
            p[:,0] += 10*state["r"](760,600,orig[:,2])
        k.data.foreach_set("co",np.asarray(p*.001,np.float32).ravel())
        if k.name=="Basis":
            tail.data.vertices.foreach_set("co",np.asarray(p*.001,np.float32).ravel())
    tail.data.update()
    if mode=="relief":
        o = obj["QY_Trouser_L"]
        x,y,z = state["arr"](o.data.vertices,"co",3).astype(float).T*1000
        ramp = state["r"]
        w = ramp(610,715,z)*ramp(920,845,z)*ramp(-23,-85,y)
        for name in ("Lift80_L","Lift100_L"):
            key = o.data.shape_keys.key_blocks[name]
            p = state["arr"](key.data,"co",3).astype(float)
            p[:,1] += w*.036
            key.data.foreach_set("co",np.asarray(p,np.float32).ravel())
        o.data.update()
        o = obj["QY_Trouser_R"]
        x,y,z = state["arr"](o.data.vertices,"co",3).astype(float).T*1000
        w = ramp(600,690,z)*ramp(941,858,z)*ramp(-16,-85,y)
        for name in ("Lift40_R","Lift60_R","Lift80_R","Lift100_R"):
            key = o.data.shape_keys.key_blocks[name]
            p = state["arr"](key.data,"co",3).astype(float)
            p[:,1] += w*(.03 if name in ("Lift80_R","Lift100_R") else .025)
            key.data.foreach_set("co",np.asarray(p,np.float32).ravel())
        o.data.update()
        o = obj["QY_FrontFlap"]
        x,y,z = state["arr"](o.data.vertices,"co",3).astype(float).T*1000
        for name in ("Lift80_R","Lift100_R"):
            key = o.data.shape_keys.key_blocks[name]
            p = state["arr"](key.data,"co",3).astype(float)
            p[:,2] += .045*ramp(1050,978,z)*ramp(6,-60,x)
            p[:,1] -= .019*ramp(-25,30,x)*ramp(992,916,z)+.015*ramp(36,92,x)*ramp(940,872,z)
            key.data.foreach_set("co",np.asarray(p,np.float32).ravel())
        o.data.update()
def sample(clip,t):
    move(clip,t)
    drive()
    dep = bpy.context.evaluated_depsgraph_get()
    p = state["arr"](tail.evaluated_get(dep).data.vertices,"co",3).astype(float)*1000
    ratio = lengths(p)/rest
    def tree(key):
        return BVHTree.FromObject(obj["QY_"+key],dep)
    pieces = [tree(n) for n in ("FrontFlap","Facing_L","Tail_L","Lining_L")]
    def count(n):
        other = tree(n)
        return [len(t.overlap(other)) for t in pieces]
    return dict(lo=round(float(ratio.min()),5),hi=round(float(ratio.max()),5),above=int((ratio>2).sum()),
                hand=watch(),cuff=count("Cuff_L"),forearm=count("Forearm_L"),L=count("Trouser_L"),R=count("Trouser_R"))
import sys
from mathutils import Vector
stills = "--shots" in sys.argv
if stills:
    sc = bpy.context.scene
    folder = work/"Compare"
    folder.mkdir(exist_ok=True)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = "CPU"
    sc.cycles.samples = 6
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x,sc.render.resolution_y = 512,512
    sc.world = bpy.data.worlds.new("Study")
    sc.world.color = (.15,.18,.22)
    cam = bpy.data.objects.new("TA",bpy.data.cameras.new("TA"))
    sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    sc.camera = cam
    for i,(loc,power) in enumerate([((-2,-3,4),270),((3,-2,2.3),130),((1,1,3),155)]):
        o = bpy.data.objects.new(str(i),bpy.data.lights.new(str(i),'AREA'))
        sc.collection.objects.link(o)
        o.data.energy,o.data.size = power,2.2
        o.location = loc
        o.rotation_euler = (Vector((0,0,1.2))-o.location).to_track_quat('-Z','Y').to_euler()


    def draw(target,view,width,n):
        cam.location = Vector(target)+Vector(view).normalized()*3
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale = width
        sc.render.filepath = str(folder/(str(n)+".png"))
        bpy.ops.render.render(write_still=True)




    def photograph(label):
        for i in (33,70,100):
            move("Run",i/120)
            drive()
            center = obj["Armature"].pose.bones["pelvis"].head.copy()
            center.z -= .09
            draw(center,(-1,.55,.24) if i==33 else (.83,.65,.22),.80,label+str(i))
            if i==70:
                pts = tail.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
                p = sum((pts[k].co for k,v in state["pairs"]),Vector())/50
                draw(p,(1,.86,.08),.22,label+"Seam")
                draw(p,(1,-.18,-.48),.19,label+"Low")


out = {}
for mode in (("sent","soft","relief") if __name__=="__main__" else ()):
    patch(mode)
    if stills:
        photograph(mode)
        continue
    rows = {str(i):sample("Run",i/120) for i in range(157)}
    for i,k,t in ((59,"RunBackStop",.025),(62,"RunBackStop",.15),(63,"RunBackStop",.191666667),
                  (69,"DodgeBack",5/24),(75,"DodgeBackSettle",11/24-.28),(134,"DodgeRight",.13)):
        rows["f"+str(i)] = sample(k,t)
    for i in range(14):
        rows["f"+str(113+i)] = sample("Jump",i/24)
    out[mode] = rows
    print(mode,max((v["hi"],k) for k,v in rows.items()),min(v["lo"] for v in rows.values()),
          max(v["above"] for v in rows.values()),[sum(bool(v[k]) if k=="hand" else bool(sum(v[k])) for v in rows.values()) for k in ("hand","cuff","forearm")],flush=True)
    (work/"falloff.json").write_text(json.dumps(out))
