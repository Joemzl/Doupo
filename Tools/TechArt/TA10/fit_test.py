"""Live diagnostic poses on the locked FitA copy."""
from pathlib import Path
import runpy
import bpy
import math
import json
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

fit = runpy.run_path(str(Path(__file__).with_name("fit_bind.py")))
D = fit["DIR"]
V = Vector
I = Matrix.Identity(4)


def pose(yaw=0,down=0,shrug=0,knee=0,blink=0,fist=0,look=0):
    rig = bpy.data.objects["Armature"]
    for b in rig.pose.bones:
        b.matrix_basis = I
    def rotate(key,angle,axis):
        bone = rig.pose.bones[key]
        m = bone.bone.matrix_local.to_3x3()
        bone.rotation_quaternion = (m.inverted() @ Matrix.Rotation(math.radians(angle),3,axis) @ m).to_quaternion()
    rotate("head",yaw,"Z")
    b = rig.pose.bones["head"]
    m = b.bone.matrix_local.to_3x3()
    b.rotation_quaternion = b.rotation_quaternion @ (m.inverted() @ Matrix.Rotation(math.radians(down),3,"X") @ m).to_quaternion()
    rotate("clavicle_l",-shrug,"Y")
    rotate("clavicle_r",shrug,"Y")
    rotate("thigh_l",-knee,"X")
    rotate("calf_l",knee*1.15,"X")
    fit["set_face"](blink,look,look*2/3,fist,fist)


CASES = dict(rest={},left=dict(yaw=45),right=dict(yaw=-45),up=dict(down=-20),down=dict(down=20),
             left_down=dict(yaw=45,down=20),left_up=dict(yaw=45,down=-20),
             shrug=dict(shrug=12),stress=dict(shrug=12,yaw=45,down=20,look=15,blink=1),
             half=dict(fist=.5,blink=.5),full=dict(fist=1,look=-15),knee=dict(knee=78,fist=1))


def scan(dep,detail=False):
    cache = {}
    def get(k):
        if k not in cache:
            cache[k] = BVHTree.FromObject(bpy.data.objects[k],dep)
        return cache[k]
    out = {}
    for a,b in [("Head_H35","Collar"),("Head_H35","Tunic"),("Head_H35","Ring"),("Ring","Tunic"),
                ("Ring","Neck"),("Tail_L","Trouser_L"),("FrontFlap","Trouser_L"),("BackFlap","Trouser_L"),
                ("Sleeve_L","Tunic"),("Cuff_L","Tunic"),("Palm_L","Ring"),("Cuff_L","Collar")]:
        pairs = get("QY_"+a).overlap(get("QY_"+b))
        out[a+"_"+b] = len(pairs)
        if detail and a=="Head_H35" and b=="Collar" and pairs:
            ob = bpy.data.objects["QY_Head_H35"].evaluated_get(dep)
            xyz = [ob.data.polygons[i].center.copy()*100 for i in {p[0] for p in pairs}]
            out["collar_box_cm"] = [[round(f(v),3) for v in zip(*xyz)] for f in (min,max)]
    for s in "LR":
        fingers = ["Digit_"+n+"_"+s for n in ("Index","Middle","Ring","Pinky","Thumb")]
        out["palm_"+s] = [len(get("QY_Palm_"+s).overlap(get(k))) for k in fingers]
        out["digit_"+s] = sum(len(get(k).overlap(get(j))) for i,k in enumerate(fingers) for j in fingers[:i])
    return out


def main():
    bpy.ops.wm.open_mainfile(filepath=str(fit["OUT"]),load_ui=False,use_scripts=False)
    result = {}
    for name,args in CASES.items():
        pose(**args)
        row = scan(bpy.context.evaluated_depsgraph_get(),True)
        result[name] = row
        print(name,row["Head_H35_Collar"],row.get("collar_box_cm"),row["digit_L"],row["palm_L"],
              row["Tail_L_Trouser_L"],row["FrontFlap_Trouser_L"],row["Ring_Tunic"],flush=True)
    (D/"checks.json").write_text(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
