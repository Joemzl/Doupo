"""PM-28 Wear2: local corrective study, always in an unsaved copy."""
from pathlib import Path
import runpy,sys,json,bpy
import numpy as np
from mathutils import Vector,Quaternion
import math
api = runpy.run_path(str(Path(__file__).with_name("wear_seam.py")),run_name="p1")
data,patch,sample,state,work,obj = [api[k] for k in ("data","patch","sample","state","work","obj")]
arr,r = state["arr"],state["r"]
bones = obj["Armature"].pose.bones
def pose(t,dodge=False,trial=0):
    row = data["at"]("Dodge" if dodge else "Run",t if dodge else t%.6)
    for name,(q,p) in row.items():
        bones[name].rotation_quaternion=q
        bones[name].location=p
    if trial and not dodge:
        swing_right(t,trial)
    data["fit"]["set_face"](0,0,0,.58,.58)
    return data["drive"]()

def swing_right(t,trial,gain=1.):
    bpy.context.view_layer.update()
    arm = bones["upperarm_r"]
    basis = arm.matrix.to_quaternion() @ arm.rotation_quaternion.inverted()
    v = basis.inverted() @ (bones["pelvis"].matrix @ bones["pelvis"].bone.matrix_local.inverted()).to_quaternion() @ Vector((0,-1,0))
    phase = (t-.3)%.6
    amount = r(.00,.077,phase)*r(.478,.35,phase)
    arm.rotation_quaternion = Quaternion(v,math.radians(-trial*amount*gain)) @ arm.rotation_quaternion


def change(strength):
    o = obj["QY_FrontFlap"]
    x,y,z = arr(o.data.vertices,"co",3).astype(float).T*1000
    for a in (40,60,80,100):
        k = o.data.shape_keys.key_blocks[f"Lift{a}_R"]
        p = backup[k.name].copy()
        side = r(40,-64,x)
        tip = r(977,810,z)
        amt = r(15,69,a)*side*tip*strength
        p[:,2] -= amt*(.125+.005*r(-50,-144,x))
        p[:,1] -= amt*.045
        p[:,0] -= amt*.049*r(-50,-144,x)
        k.data.foreach_set("co",np.asarray(p,np.float32).ravel())
    o.data.update()

def relief():
    patch("soft")
    patch("relief")
    for k in obj["QY_FrontFlap"].data.shape_keys.key_blocks:
        backup[k.name] = arr(k.data,"co",3).astype(float)

backup = {}

def adjust():
    relief()
    change(.82)
    for label,sign in (("FrontFlap",-1),("BackFlap",1)):
        o=obj["QY_"+label]
        x,y,z=arr(o.data.vertices,"co",3).astype(float).T*1000
        for key in o.data.shape_keys.key_blocks:
            if key.name=="Basis":continue
            if key.name!="Spread_R":continue
            p=arr(key.data,"co",3).astype(float)
            gain=r(-80,-134,x)*r(1045,865,z)
            p[:,1] += sign*.012*gain
            p[:,0] += sign*.008*gain
            key.data.foreach_set("co",np.asarray(p,np.float32).ravel())
        o.data.update()

def angles(n):
    if n<60:
        return (.366666667+(n-12)/30,False,(-250,160,26))
    if n<120:
        return (.366666667+(n-72)/30,False,(220,-200,26))
    return ((n-671)/30,True,(-480,116,170))

def render():
    sc=bpy.context.scene
    sc.render.engine="CYCLES"
    sc.cycles.device="CPU"
    sc.cycles.samples=3
    sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True
    sc.render.resolution_x=sc.render.resolution_y=400
    sc.render.resolution_percentage=100
    sc.render.use_persistent_data=True
    sc.render.image_settings.file_format="PNG"
    sc.world=bpy.data.worlds.new("Study")
    sc.world.color=(.18,.20,.23)
    cam=bpy.data.objects.new("TA",bpy.data.cameras.new("TA"))
    sc.collection.objects.link(cam)
    sc.camera=cam
    cam.data.type="ORTHO"
    cam.data.ortho_scale=1.14
    for i,(loc,power) in enumerate([((-2,-3,4),270),((3,-2,2.3),130),((1,1,3),155)]):
        o=bpy.data.objects.new(str(i),bpy.data.lights.new(str(i),'AREA'))
        sc.collection.objects.link(o)
        o.data.energy,o.data.size=power,2.2
        o.location=loc
        o.rotation_euler=(Vector((0,0,1.2))-o.location).to_track_quat('-Z','Y').to_euler()
    for mode in (("hem04",) if "--hem04" in sys.argv else ("sent","p1","right26")):
        if mode=="hem04":hem04()
        if mode=="p1":adjust()
        folder=work/("Shots"+mode)
        folder.mkdir(exist_ok=True)
        for i,n in enumerate([*range(7,25),*range(67,85),*range(671,680)]):
            if "--still" in sys.argv and n not in (12,72,74,76,677,678):continue
            t,dodge,view=angles(n)
            pose(t,dodge,26 if mode=="right26" else 14 if mode=="hem04" else 0)
            target=Vector((0.,0.,.785))
            cam.location=target+Vector(view).normalized()*3.
            cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
            sc.render.filepath=str(folder/(f"{i:03}.png"))
            bpy.ops.render.render(write_still=True)

def scan():
    from mathutils.bvhtree import BVHTree
    out={}
    for trial in (-1,0,16,18,22,26,30):
        if trial==0:adjust()
        result={}
        for i in range(72):
            pose(i/120,False,max(trial,0))
            dep=bpy.context.evaluated_depsgraph_get()
            tree=lambda k:BVHTree.FromObject(obj[k],dep)
            front=tree("QY_FrontFlap")
            hands=["QY_Palm_R","QY_Forearm_R","QY_Cuff_R"]+["Digit_"+n+"_R" for n in ("Thumb","Index","Middle","Ring","Pinky")]
            tests=hands+["QY_Trouser_R","QY_Trouser_L"]
            hits={k:v for k in tests if (v:=len(front.overlap(tree(k))))}
            if hits:result[i]=hits
        out[trial]=result
        print("P1",trial,{k:[i for i,v in result.items() if k in v] for k in ("QY_Palm_R","QY_Trouser_R","QY_Trouser_L")},flush=True)
    (work/"right.json").write_text(json.dumps(out))

def hem04():
    from hashlib import sha256
    import shutil
    relief()
    for file,digest in (("Assembly/Hem04/Front.npz","79d406875a452ee6d29691a57e65666f66b8f1d8ee8c981dc6f487b460513259"),
                        ("hem_right.py","342293d56a66e534f6505c778274d91317ba9ec366c8d69c4ecf53323f900189")):
        copy = work/Path(file).name
        shutil.copyfile(state["source"]/file,copy)
        assert sha256(copy.read_bytes()).hexdigest()==digest
    mod = runpy.run_path(str(work/"hem_right.py"))
    mod["replace_trial"](obj["QY_FrontFlap"],work/"Front.npz")
    bpy.context.view_layer.update()

def hem_release():
    hem04()
    # A local basis translation, identical in every key. No added driver.
    tail = obj["QY_Tail_L"]
    x = arr(tail.data.vertices,"co",3).copy()
    offset = .006*r(.8,.64,x[:,2])
    for k in tail.data.shape_keys.key_blocks:
        p = arr(k.data,"co",3).copy()
        p[:,0] += offset
        k.data.foreach_set("co",p.astype(np.float32).ravel())
        if k.name=="Basis":
            tail.data.vertices.foreach_set("co",p.astype(np.float32).ravel())
    tail.data.update()
    bpy.context.view_layer.update()

    import os
    if os.getenv("TA10_PANTS")=="1":
        pants_trial()

def pants_trial():
    # Existing control, only the hidden right thigh. No changes to Hem04.
    o=obj["QY_Trouser_R"]
    assert not o.data.shape_keys.key_blocks.get("Spread_R")
    x,y,z=arr(o.data.vertices,"co",3).astype(float).T*1000
    key=o.shape_key_add(name="Spread_R",from_mix=False)
    gain=r(485,615,z)*r(961,851,z)*r(75,-25,y)
    xyz=np.stack((x+36*gain*r(-40,-125,x),y+23*gain*r(25,-89,y),z),axis=1)
    key.data.foreach_set("co",np.asarray(.001*xyz,np.float32).ravel())
    o.data.update()
    bpy.context.view_layer.update()

    low=o.shape_key_add(name="Lift20_R",from_mix=False)
    relax=r(-103,-144,x)*r(750,845,z)*r(927,870,z)*r(16,-35,y)
    low.data.foreach_set("co",np.asarray(.001*np.stack((x+6*relax,y+3*relax,z),axis=1),np.float32).ravel())
    # Tuck the existing medial return into the thigh. Preserve key deltas and avoid the waist seam.
    medial=r(680,808,z)*r(940,866,z)
    inner=medial*r(-112,-36,x)
    for k in o.data.shape_keys.key_blocks:
        coords=arr(k.data,"co",3).copy()
        coords[:,0] -= .00073*np.maximum(0,x+108)*medial
        coords[:,1] += .027*inner*r(10,-72,y)
        coords[:,2] += .025*inner
        k.data.foreach_set("co",coords.astype(np.float32).ravel())
        if k.name=="Basis":
            o.data.vertices.foreach_set("co",coords.astype(np.float32).ravel())
    o.data.update()
    bpy.context.view_layer.update()

def bilateral():
    from mathutils.bvhtree import BVHTree
    versions={}
    hem = "--hem04" in sys.argv
    if hem:hem04()
    for label in ((("H8","H10","H11","H12","H14") if "--short" in sys.argv else ("H0","H12","H14","H16")) if hem else ("sent","p1","right26")):
        if label=="p1":
            adjust()
        frames=[]
        for i in range(157):
            t=i/120
            data["move"]("Run",t)
            if label=="right26" or hem:
                # Diagnostic only. The stop takes the last cyclic value to zero.
                swing_right(min(t,1.1)+.1,int(label[1:]) if hem else 26,r(.04,.18,t)*r(1.20 if "--short" in sys.argv else 1.26,1.1,t))
            data["drive"]()
            dep=bpy.context.evaluated_depsgraph_get()
            def tree(k):
                return BVHTree.FromObject(obj[k],dep)
            pieces={k:tree("QY_"+k) for k in ("FrontFlap","BackFlap","Facing_L","FacingRear_L","Tail_L","Lining_L","Belt","Tunic","Trouser_L","Trouser_R","Head_H35")}
            hits={}
            for s in "LR":
                for k in ["QY_Palm_"+s,"QY_Cuff_"+s,"QY_Forearm_"+s]+["Digit_"+j+"_"+s for j in ("Thumb","Index","Middle","Ring","Pinky")]:
                    hand=tree(k)
                    result={part:n for part,piece in pieces.items() if (n:=len(hand.overlap(piece)))}
                    if result:hits[k]=result
            xyz={s:[round(v*1000,3) for v in bones["hand_"+s].head] for s in "lr"}
            frames.append(dict(i=i,wrist_mm=xyz,hits=hits))
        versions[label]=frames
        print("BOTH",label,[(s,sum(any(k.endswith("_"+s) and ("Palm" in k or "Digit" in k) for k in it["hits"]) for it in frames)) for s in "LR"],flush=True)
        (work/("short.json" if "--short" in sys.argv else "hem04.json" if hem else "both.json")).write_text(json.dumps(versions))

if __name__=="__main__":
    if "--both" in sys.argv:
        bilateral()
    elif "--scan" in sys.argv:
        scan()
    else:
        render()
