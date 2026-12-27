"""Read-only fitting trial for QY_01, TA-10 65af085. Work on a private copy."""
from pathlib import Path
import sys, json, math, hashlib, runpy
import numpy as np
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

TA='5460c55826e2fed8b8fc3a00e29da56f4bc3389e67e54d80884fb94ff922159d'
objects=bpy.data.objects
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==TA
rig=objects['Armature']
assert len(rig.data.bones)==22
digits=['Index','Middle','Ring','Pinky','Thumb']


def pose(yaw=0,down=0,shrug=0,knee=0,fist=0):
    for b in rig.pose.bones:
        b.matrix_basis=Matrix.Identity(4)
    for key,angle,axis in [('head',yaw,'Z'),('head',down,'X'),('clavicle_l',-shrug,'Y'),
                           ('clavicle_r',shrug,'Y'),('thigh_l',-knee,'X'),('calf_l',knee*1.15,'X')]:
        b=rig.pose.bones[key]
        m=b.bone.matrix_local.to_3x3()
        b.rotation_quaternion=b.rotation_quaternion@(m.inverted()@Matrix.Rotation(math.radians(angle),3,axis)@m).to_quaternion()
    rig['Fist_L']=rig['Fist_R']=float(fist)
    rig.update_tag()
    bpy.context.view_layer.update()


def scan(detail=False):
    dep=bpy.context.evaluated_depsgraph_get()
    cache={}
    def tree(name):
        if name not in cache:cache[name]=BVHTree.FromObject(objects[name],dep)
        return cache[name]
    def count(a,b):
        pairs=tree(a).overlap(tree(b))
        if detail and pairs and not a.startswith('Digit'):
            ob=objects[a]
            ids=np.unique([i for i,j in pairs])
            points=np.array([ob.data.polygons[i].center for i in ids])*1000
            live=np.array([ob.evaluated_get(dep).data.polygons[i].center for i in ids])*1000
            print(a,len(pairs),'base',points.min(0).round(),points.max(0).round(),'posed',live.min(0).round(),live.max(0).round())
        return len(pairs)
    q={}
    for a,b in [('Head_H35','Collar'),('FrontFlap','Trouser_L'),('Tail_L','Trouser_L'),
                ('BackFlap','Trouser_L'),('Tail_L','FrontFlap')]:
        q[a+'_'+b]=count('QY_'+a,'QY_'+b)
    for s in 'LR':
        names=['Digit_'+f+'_'+s for f in digits]
        pairs={a.split('_')[1]+'-'+b.split('_')[1]:count(a,b) for i,a in enumerate(names) for b in names[:i]}
        q['digit_'+s]=sum(pairs.values())
        q['pairs_'+s]={k:v for k,v in pairs.items() if v}
        q['palm_'+s]=[len(tree('QY_Palm_'+s).overlap(tree(n))) for n in names]
    return q
def establish():
    ref=runpy.run_path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/review.py')
    sc=ref['studio'](Vector((0,0,.92)),1.89,624,3)
    return sc,ref

def snap(sc,ref,path,label,center,span,angle):
    sc.camera.data.ortho_scale=span
    ref['shoot'](sc,Vector(center),span,path,label,angle)


def ramp(lo,hi,x):
    t=np.clip((x-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)


def change(rest,yaw,down,shrug):
    x,y,z=rest.T
    p=rest.copy()
    front=ramp(1415,1457,z)*ramp(-12,-48,y)*ramp(22,48,abs(x))
    back=ramp(1400,1447,z)*ramp(12,31,y)*ramp(50,12,abs(x))
    p[:,2]-=12*front*max(0,down/20)*min(1,abs(yaw)/35)
    p[:,1]+=6*back*max(0,down/20)
    return p


def collar_trial():
    folder=Path(sys.argv[-1]).resolve()
    folder.mkdir(exist_ok=False)
    sc,ref=establish()
    ob=objects['QY_Collar']
    rest=np.array([v.co for v in ob.data.vertices])*1000
    cases={'00_Neutral':(0,0,0),'01_Down':(0,20,0),'02_LeftDown':(45,20,0),
           '03_Shrug':(45,20,12),'04_Left':(45,0,0),'05_Right':(-45,0,0),
           '06_RightDown':(-45,20,0),'07_Up':(0,-20,0),'08_LeftUp':(45,-20,0),
           '09_RightUp':(-45,-20,0),'10_Shoulder':(0,0,12)}
    measures={}
    for tag,(yaw,down,shrug) in cases.items():
        row={}
        for stage in ['Before','After']:
            pts=rest if stage=='Before' else change(rest,yaw,down,shrug)
            for v,c in zip(ob.data.vertices,pts*.001):v.co=c
            ob.data.update()
            pose(yaw,down,shrug)
            row[stage]=scan()['Head_H35_Collar']
            if tag[:2] in ['01','02','03']:
                view={'01':((0,.030,1.453),.205,161),'02':((.035,-.032,1.463),.224,65),
                      '03':((0,-.025,1.443),.37,5)}[tag[:2]]
                snap(sc,ref,folder,tag+'_'+('1' if stage=='Before' else '2')+stage,*view)
        measures[tag]=row
    print(measures)
    (folder/'pairs.json').write_text(json.dumps(measures,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    collar_trial()
