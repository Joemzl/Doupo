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
    for mode in ("sent","p1","right26"):
        if mode=="p1":adjust()
        folder=work/("Shots"+mode)
        folder.mkdir(exist_ok=True)
        for i,n in enumerate([*range(7,25),*range(67,85),*range(671,680)]):
            if "--still" in sys.argv and n not in (12,72,74,76,677,678):continue
            t,dodge,view=angles(n)
            pose(t,dodge,26 if mode=="right26" else 0)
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

def bilateral():
    from mathutils.bvhtree import BVHTree
    versions={}
    for label in ("sent","p1","right26"):
        if label=="p1":
            adjust()
        frames=[]
        for i in range(157):
            t=i/120
            data["move"]("Run",t)
            if label=="right26":
                # Diagnostic only. The stop takes the last cyclic value to zero.
                swing_right(min(t,1.1)+.1,26,r(.04,.18,t)*r(1.26,1.1,t))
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
        (work/"both.json").write_text(json.dumps(versions))

if __name__=="__main__":
    if "--both" in sys.argv:
        bilateral()
    elif "--scan" in sys.argv:
        scan()
    else:
        render()
