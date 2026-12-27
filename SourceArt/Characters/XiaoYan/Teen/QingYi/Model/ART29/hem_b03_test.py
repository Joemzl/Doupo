"""Local panel corrections for the TA-10 B study. All units in the solver are mm."""
from pathlib import Path
import sys, runpy, json, hashlib
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder=Path(sys.argv[-2]).resolve()
out=Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False)
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
assert hashlib.sha256((folder/'panels.npz').read_bytes()).hexdigest()=='fe28b4e325083b6a773f78a1147c3ff65cec1834dae8a80eddac4fde7b590254'
assert hashlib.sha256((folder/'swing.csv').read_bytes()).hexdigest()=='4632872864bf5dfce3a74ba96e4e94463f1dc378e214ac284e9290d7429f1ce6'
obs=bpy.data.objects
rig=obs['Armature']
hand=['QY_Palm_L']+['Digit_'+n+'_L' for n in ('Thumb','Index','Middle','Ring','Pinky')]
parts=['FrontFlap','Facing_L','Tail_L','Lining_L']
pieces=['QY_'+p for p in parts]
checks=['QY_Trouser_L','QY_Trouser_R','QY_Cuff_L','QY_Forearm_L']


def matrix(name):
    b=rig.pose.bones[name]
    return np.array(b.matrix@b.bone.matrix_local.inverted())


def xyz(data):
    buf=np.empty(len(data)*3,np.float32)
    data.foreach_get('co',buf)
    return buf.reshape(-1,3).astype(float)*1000


def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


rest={n:xyz(obs[n].data.vertices) for n in pieces}
def studio():
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=3
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.render.use_persistent_data=True
    sc.render.resolution_x=sc.render.resolution_y=512
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('Trial')
    sc.world.color=(.15,.18,.22)
    cam=bpy.data.objects.new('Study',bpy.data.cameras.new('Study'))
    sc.collection.objects.link(cam)
    cam.data.type='ORTHO'
    sc.camera=cam
    for i,(loc,power) in enumerate([((-2,-3,4),270),((3,-2,2.3),130),((1,1,3),155)]):
        light=bpy.data.objects.new(str(i),bpy.data.lights.new(str(i),'AREA'))
        sc.collection.objects.link(light)
        light.data.energy,light.data.size=power,2.2
        light.location=loc
        light.rotation_euler=(Vector((0,0,1.2))-light.location).to_track_quat('-Z','Y').to_euler()
    return sc


def shot(sc,f,step,rear=False):
    target=rig.pose.bones['pelvis'].head.copy()+Vector((.04,-.05,-.068))
    view=(.32,1,.19) if rear else (.72,-1,.14)
    cam=sc.camera
    cam.location=target+Vector(view).normalized()*3
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=.722
    sc.render.filepath=str(out/(f'F{f:02}_'+('B' if rear else 'A')+str(step)+'.png'))
    bpy.ops.render.render(write_still=True)

root=Path(__file__).resolve().parent
runpy.run_path(str(root/'hem_preview_color.py'))['sync_materials']()
sc=studio()

def init_movie():
    import ast,math
    path=folder/'ta_movie.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='d35e4f57765ab6ee2c57c861faf74506a753d883d137ce2826d8a49075c6f165'
    tree=ast.parse(path.read_bytes())
    tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('update','init','matrix','ramp')]
    assert len(tree.body)==4
    with np.load(folder/'panels.npz') as panels:
        keys=[name[2:] for name in panels.files if name.startswith('4_')]
    ctx=dict(np=np,bpy=bpy,math=math,bones=rig.pose.bones,obj=obs,b={'pieces':keys},
             arr=lambda v,k,n:(xyz(v)/1000).astype(np.float32))
    exec(compile(tree,path.name,'exec'),ctx)
    ctx['base']=ctx['init']()
    return ctx['update'],ctx['base']



def load_tracks():
    rows={}
    ad=rig.animation_data_create()
    for fn,keys,h in [('Swing.blend',['RunStartClear','RunClear'],'fd530e1976ada4fac03fb51e0cf7e85d471cb54241f7a124a6256bfab1316a6a'),
                      ('Ground_JumpB.blend',['RunStart','Run','RunStop'],'1173b2297ab824fec39b3eb70d17e35d1f8b6bd924d400230882bdac31a31258')]:
        path=folder/fn
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):
            dst.actions=['A_QY_'+k for k in keys]
        for key,action in zip(keys,dst.actions):
            ad.action=action
            ad.action_slot=action.slots[0]
            rows[key]=seq=[]
            for i in range(round(60*action['duration_s'])+1):
                bpy.context.scene.frame_set(i+1)
                seq.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in rig.pose.bones})
        ad.action=None
    return rows


def live(t,new=True):
    k='RunStart' if t<.2 else 'Run' if t<1.1 else 'RunStop'
    if new and t<1.1:k+='Clear'
    u=(t if t<.2 else (t+.1)%.6 if t<1.1 else t-1.1)*60
    frames=tracks[k]
    i=min(int(u),len(frames)-2)
    for n,(rot,v) in frames[i].items():
        bone=rig.pose.bones[n]
        bone.rotation_quaternion=rot.slerp(frames[i+1][n][0],u-i)
        bone.location=v.lerp(frames[i+1][n][1],u-i)
    for n in rig.keys():
        if n.startswith(('Test_','Look')):rig[n]=0.
    rig['Fist_L']=rig['Fist_R']=float(.58*min(ramp(0,.08,t),ramp(1.3,1.18,t)))
    rig.update_tag()
    bpy.context.view_layer.update()
    hip=update(14)
    dep=bpy.context.evaluated_depsgraph_get()
    pelvis=matrix('pelvis')
    p={n:(xyz(obs[n].evaluated_get(dep).data.vertices)-pelvis[:3,3]*1000)@pelvis[:3,:3] for n in pieces}
    wrist=1000*(np.linalg.inv(pelvis)@np.array([*rig.pose.bones['hand_l'].head,1]))[:3]
    return p,hip,wrist


tracks=load_tracks()
update,cache=init_movie()

def self_count(n):
    dep=bpy.context.evaluated_depsgraph_get()
    ob=obs[n]
    m=ob.evaluated_get(dep).data
    tree=BVHTree.FromObject(ob,dep)
    pairs=tree.overlap(tree)
    return sum(1 for i,j in pairs if i<j and set(m.polygons[i].vertices).isdisjoint(m.polygons[j].vertices))

lib=runpy.run_path(str(root/'hem_b03.py'))
delta=lib['prepare'](cache,root/'Assembly/Hem03')

import csv


def measure(details):
    dep=bpy.context.evaluated_depsgraph_get()
    trees={}
    def tree(n):
        if n not in trees:
            trees[n]=BVHTree.FromObject(obs[n],dep)
        return trees[n]
    def cross(a,b):
        return len(tree(a).overlap(tree(b)))
    targets=pieces+['QY_'+n for n in ['Tunic','Belt','Trouser_L','BackFlap','FacingRear_L','Head_H35']]
    r={'palm':sum(cross(h,n) for h in hand for n in targets)}
    if details:
        for c in checks:
            r[c[3:]]=sum(cross(n,c) for n in pieces[:3])
        for n in pieces:
            r['self_'+n[3:]]=self_count(n)
        r['liner_pants']=cross(pieces[3],checks[0])
        r['liner_facing']=cross(pieces[3],pieces[1])
        r['liner_front']=cross(pieces[3],pieces[0])
        r['front_facing']=cross(pieces[0],pieces[1])
    return r


def view(i,step):
    if i in range(65,101,5):
        shot(sc,i//5,step)
        if i in (65,90):
            shot(sc,i//5,step,True)


def evaluate():
    table=list(csv.DictReader((folder/'swing.csv').open()))
    rows=[]
    for i in range(157):
        row=dict(i=i,seconds=round(i/120,8))
        for new in (False,True):
            p,hip,wrist=live(i/120,new)
            ref=table[157*int(new)+i]
            error=max(abs(wrist[j]-float(ref['wrist'+c])) for j,c in enumerate('XYZ'))
            assert error<.03,(i,error,wrist,ref)
            row['err'+str(int(new))]=round(error,5)
            a=measure(new)
            assert (a['palm']>0)==(int(ref['intersections'])>0),(i,a,ref)
            view(i,1+int(new))
            factor=lib['apply_once'](cache,matrix,delta,hip)
            b=measure(new)
            if new:
                view(i,3)
                row.update(hip=hip[0],drift=hip[1],fold=hip[2],drape=round(factor,6))
                for k,v in a.items():
                    row['swing_'+k]=v
                    row['both_'+k]=b[k]
                dep=bpy.context.evaluated_depsgraph_get()
                pelvis=matrix('pelvis')
                for n in pieces:
                    after=(xyz(obs[n].evaluated_get(dep).data.vertices)-pelvis[:3,3]*1000)@pelvis[:3,:3]
                    expected=delta[n]*(factor if n==pieces[0] else 1) if n in delta else 0.
                    if n=='QY_Lining_L':
                        t=ramp(86,96,hip[0])
                        expected=expected*np.array([1+t,1-2*t,1])
                    assert abs(after-p[n]-expected).max()<.001,(i,n)
            else:
                row.update(original=a['palm'],cloth=b['palm'])
        rows.append(row)
    with (out/'samples.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for key in ['original','cloth','swing_palm','both_palm']:
        print(key,sum(row[key]>0 for row in rows))


evaluate()
