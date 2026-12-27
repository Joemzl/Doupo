"""Pinned ART-29 / TA-10 P1 offline test against native Wear2 cameras."""
from pathlib import Path
import sys,hashlib
base=Path(__file__).resolve().parent
fixture=(base/'wear_sweep.py').read_bytes()
assert hashlib.sha256(fixture).hexdigest()=='74326ea51da8befe14c24e50e6743936d136322af495c7a6719965cbf8ab82a5'
exec(fixture.decode().split('\nrows=[]')[0])
from bpy_extras.object_utils import world_to_camera_view
assert hashlib.sha256((folder/'Full.log').read_bytes()).hexdigest()=='594d74ad4e8bdc36e96bcf738eceefe4aa928dbc3c5ad6a68f94b18284735fc3'
import re
text=(folder/'Full.log').read_text(encoding='utf-8-sig',errors='replace')

def table(name):
    return {int(i):s for i,s in re.findall('M1'+name+r' frame=(\d+) (.*)',text)}
samples,bones=map(table,['Sample','Bones'])
def point(s,k):
    q=re.search(r'\b'+k+r'=\((.*?)\)',s)[1]
    return np.array(list(map(float,re.findall(r'-?\d+(?:\.\d+)?',q))))

def film_pose(frame):
    s=samples[frame]
    x,y=point(s,'face')
    rotation=np.array([[x,-y,0],[y,x,0],[0,0,1]])
    if frame<100:
        i=(frame%60-4)*4
        if i==80:i=76
        if i>80:i=132+(frame%60-24)*4
        pose(i)
    else:
        i=frame-671
        poseSet=cold['A_QY_Dodge']
        timestep=min(poseSet,key=lambda q:abs(float(q)-i/30))
        ps=poseSet[timestep]
        world={p.name:to_bl@ue(ps[p.name])@ue(cold['rest'][p.name]).inverted()@to_bl.inverted()@p.bone.matrix_local for p in rig.pose.bones}
        for p in rig.pose.bones:
            mat=world[p.name]
            if p.parent:mat=p.parent.bone.matrix_local@world[p.parent.name].inverted()@mat
            mat=p.bone.matrix_local.inverted()@mat
            p.rotation_quaternion=mat.to_quaternion()
            p.location=mat.translation
        rig['Fist_L'],rig['Fist_R']=.12,.78
        rig.update_tag()
        bpy.context.view_layer.update()
    w=drive()
    ids=['hip','left','right','handL','handR','chest']
    names=['pelvis','foot_l','foot_r','hand_l','hand_r','spine_02']
    actual=(np.array([point(bones[frame],n) for n in ids])-point(s,'p'))@rotation
    pred=np.array([rig.pose.bones[n].head[:] for n in names])@np.array(to_bl.inverted())[:3,:3].T
    err=10*np.max(np.linalg.norm(actual-pred,axis=1))
    return w,err

front=obj['QY_FrontFlap']
rest=parts['FrontFlap'][2]
def local(o):
    m=matrix('pelvis')
    return (evaluated(o)-1000*m[:3,3])@m[:3,:3]
def collisions():
    dg=bpy.context.evaluated_depsgraph_get()
    def tree(k):return BVHTree.FromObject(obj['QY_'+k],dg)
    a=tree('FrontFlap')
    return [len(a.overlap(tree(n))) for n in ['Trouser_R','Trouser_L','Facing_L','BackFlap']]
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



sc=studio()
sc.render.resolution_x=sc.render.resolution_y=384
def camera(frame,ver):
    s=samples[frame]
    x,y=point(s,'face')
    rot=np.array([[x,-y,0],[y,x,0],[0,0,1]])
    cam=scene.camera
    cam.data.type='PERSP'
    t=np.array(to_bl)[:3,:3]
    cam.location=Vector(t@rot.T@(point(s,'eye')-point(s,'p')))
    target=Vector(t@rot.T@(point(bones[frame],'hip')-point(s,'p')))+Vector((0,-.065,.004))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=36*(target-cam.location).length/.82
    sc.render.filepath=str(out/('F%03d_%s.png'%(frame,ver)))
    bpy.ops.render.render(write_still=True)
def both_hands():
    dep=bpy.context.evaluated_depsgraph_get()
    def tree(k):return BVHTree.FromObject(obj[k],dep)
    result={}
    targets={n:tree('QY_'+n) for n in ['FrontFlap','BackFlap','Tail_L','Facing_L','FacingRear_L','Lining_L','Tunic','Belt','Trouser_L','Trouser_R']}
    for side in 'LR':
        hand=[tree('QY_Palm_'+side)]+[tree('Digit_'+n+'_'+side) for n in ['Thumb','Index','Middle','Ring','Pinky']]
        for n,t in targets.items():
            q=sum(len(t.overlap(h)) for h in hand)
            if q:result[side+n]=q
    return result

backup={k.name:arr(k.data,'co',3).astype(float)*1000 for k in front.data.shape_keys.key_blocks}

library=runpy.run_path(str(root/'hem_right.py'))
def at(n,t):
    seq=tracks[n][1]
    return seq[round(t*120)%72]
def set_face(a,b,c,d,e):
    rig['Fist_L'],rig['Fist_R']=d,e
    rig.update_tag()
    bpy.context.view_layer.update()
ctx=dict(arr=arr,orig=raw,tail=tail,fade=profile[:,None],state=dict(arr=arr,r=lambda a,b,x:r(x,a,b)),
         r=lambda a,b,x:r(x,a,b),bpy=bpy,obj=obj,np=np,backup={},bones=rig.pose.bones,Vector=Vector,
         Quaternion=Quaternion,math=math,data=dict(at=at,fit=dict(set_face=set_face),drive=drive))
for fn,h,keep in [('wear_seam.py','e9d9fbf9c837914671f8d2bfdd180beb6001b6a7b9db87a03b172b41c8e261ed',['patch']),
                  ('trial.py','376ad40a864e5236fbbf06b0a3cfeae9881426ba0064557311950ec6d77ef830',['change','relief','adjust','pose'])]:
    tree=ast.parse(read(folder/fn,h))
    tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in keep]
    exec(compile(tree,fn,'exec'),ctx)
def variant():
    ctx['relief']()
    library['export_trial'](front,rest,out/'Front.npz')
    library['replace_trial'](front,out/'Front.npz')
    bpy.context.view_layer.update()

def arms():
    dep=bpy.context.evaluated_depsgraph_get()
    a=BVHTree.FromObject(front,dep)
    return [len(a.overlap(BVHTree.FromObject(obj['QY_'+n],dep))) for n in ['Cuff_R','Forearm_R','Cuff_L','Forearm_L']]

frames=[12,13,14,72,73,74,75,76,77,78,79,80,81,677,678,679]
rows=[]
for version in ('A','B','C'):
    if version=='B':
        variant()
    for f in frames:
        w,err=film_pose(f)
        assert err<.05,(err,f)
        if version=='C' and f<100:ctx['pose'](((f%60-4)/30+.1)%.6,False,16)
        elif version=='C':continue
        rows.append(dict(version=version,frame=f,bone_error_before_arm_mm=round(err,5),hits=both_hands(),sleeves=arms(),contacts=collisions()))
        camera(f,version)
    (out/'frames.json').write_text(json.dumps(rows,indent=1)+'\n',encoding='utf8')
scan=[]
for trial in (0,8,10,12,14,16,18,22,26):
    for i in range(72):
        ctx['pose'](i/120,False,trial)
        scan.append(dict(angle=trial,i=i,hits=both_hands(),sleeves=arms()))
    print('RUN',trial,sum(bool(x['hits']) for x in scan[-72:]),sum(any(x['sleeves']) for x in scan[-72:]),flush=True)
(out/'run.json').write_text(json.dumps(scan,separators=(',',':'))+'\n',encoding='utf8')
