"""B03f release. Run from the private TA-10 directory created by stage4."""
import runpy,os,sys,json,bpy,hashlib,csv,math
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path.cwd().parents[3]/'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
assert Path.cwd()==root.parents[6]/'Saved/ART29/F4/TA-10',(root,root.parents[6])
for flag in ('PANTS','SIDEFIT','INNER','HEM05','LINER'):os.environ['TA10_'+flag]='1'
study=runpy.run_path(str(Path.cwd()/'Tools/TechArt/TA10/wear_p1.py'),run_name='trial')
assert study['revision']()=='f'
study['hem_release']()
obs=study['obj']
rig=obs['Armature']
meshes=[o for o in obs if o.type=='MESH']
print('GEOMETRY',len(meshes),len(rig.data.bones),sum(len(o.data.polygons) for o in meshes))
selected={n.image for label in ('QY_Head_H35','QY_Tunic') for n in obs[label].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('Color_')}
assert len(selected)==2
for im in list(bpy.data.images):
    if im.name.startswith('Color_') and im not in selected:im.name='Unused_'+im.name
import re
from mathutils import Vector
d=study['data']
poses=json.loads((Path('Saved/TA10/BWear/Circle/c3poses.json')).read_bytes())
for k in poses:d['tracks'][k[5:]]=(.5 if k.endswith('066') else .4,None)
d['readback'](poses)
def focus(frame):
    line=re.search(r'M1Sample frame='+str(frame)+r' .+',Path('../Step30.log').read_text(encoding='utf8',errors='ignore'))[0]
    def info(n):return list(map(float,re.search(' '+n+r'=\(([^)]+)\)',line)[1].split(',')))
    x,y,z=info('p')
    dx,dy=info('face')
    ex,ey,ez=info('eye')
    radius=round(math.hypot(x,y))
    phase=(1/6+(frame-(65 if radius==66 else 305))/(15 if radius==66 else 12))%1
    duration=.5 if radius==66 else .4
    for name,(q,p) in d['at']('CircleL%03d'%radius,phase*duration).items():
        rig.pose.bones[name].rotation_quaternion=q
        rig.pose.bones[name].location=p
    d['fit']['set_face'](0,0,0,.58,.58)
    d['drive']()
    cam=Vector(((ex-x)*dy-(ey-y)*dx,-((ex-x)*dx+(ey-y)*dy),ez))*.01
    rot=(Vector((0,0,.76))-cam).to_track_quat('-Z','Y')
    return cam,rot
from mathutils.bvhtree import BVHTree
def scan4(frame,dst):
    cam,rot=focus(frame)
    dep=bpy.context.evaluated_depsgraph_get()
    names=['BackFlap','FrontFlap','Trouser_R','Trouser_L','FacingRear_L','Lining_L','Facing_L','Tail_L']
    trees=[BVHTree.FromObject(obs['QY_'+k],dep) for k in names]
    k=math.tan(math.radians(15))/640
    sample=np.full((270,540,4),-1,'f')
    for y in range(270):
        for x in range(540):
            ray=rot@Vector((k*(x+395.5-640),k*(359.5-y-240),-1))
            best=100
            for j,tree in enumerate(trees):
                p,n,f,t=tree.ray_cast(cam,ray,best)
                if f is None:continue
                best=t
                sample[y,x]=(j,f,n.dot(ray),t)
    print(frame,cam,list(zip(*np.unique(sample[:,:,0],return_counts=True))))
    np.save(Path('..')/(dst+str(frame)+'.npy'),sample)
apply=runpy.run_path(str(root/'body_seam.py'))['apply']
from mathutils.bvhtree import BVHTree
passes=json.loads(Path('Saved/TA10/BWear/Pass/c3poses.json').read_bytes())
for k in passes:d['tracks'][k[5:]]=(.4,None)
d['readback'](passes)
d['readback'](json.loads(Path('Saved/TA10/BWear/Hem12/c3poses.json').read_bytes()))
def inspect4(tag):
    results={}
    for label,n in [('Run',65),('PassSideL',48),('PassSideR',48),('Step',20)]:
        rows=[]
        for i in range(n):
            if label=='Run':study['pose']((40+i/4)/120)
            elif label=='Step':focus(72+i if i<8 else 315+i-8)
            else:
                d['move'](label,i/120)
                d['fit']['set_face'](0,0,0,.58,.58)
                d['drive']()
            dep=bpy.context.evaluated_depsgraph_get()
            def tree(k):return BVHTree.FromObject(obs[k],dep)
            f,b,l,r=[tree('QY_'+key) for key in ('FrontFlap','BackFlap','Trouser_L','Trouser_R')]
            hands=[tree(n+'_'+s) for s in 'RL' for n in ['QY_Palm','Digit_Thumb','Digit_Index','Digit_Middle','Digit_Ring','Digit_Pinky']]
            h=sum(len(t.overlap(hand)) for t in [f,b] for hand in hands)
            rows.append([h,len(f.overlap(r)),len(b.overlap(r)),len(f.overlap(b)),len(f.overlap(l)),len(b.overlap(l))])
        print(label,np.count_nonzero(rows,axis=0),np.max(rows,axis=0),flush=True)
        results[label]=rows
    Path('../'+tag+'.json').write_text(json.dumps(results))
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.cycles.max_bounces=1
scene.cycles.device='CPU'
scene.render.resolution_x=1280
scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('Soft')
scene.world.color=(.18,.18,.18)
for ob in list(scene.objects):
    if ob.type=='LIGHT':ob.hide_render=True
for pos,energy in [((-.9,1.4,2),32),((1.,-.8,1.25),18)]:
    l=bpy.data.lights.new('box','AREA')
    l.energy=energy;l.size=1.2
    ob=bpy.data.objects.new('box',l)
    scene.collection.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector((0,0,.83))-ob.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('TestCamera',bpy.data.cameras.new('cam'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.angle=math.radians(30)
cam.rotation_mode='QUATERNION'
def render(tag):
    for frame in (76,315,323):
        cam.location,cam.rotation_quaternion=focus(frame)
        scene.render.filepath=str(out/(tag+'_'+str(frame)+'.png'))
        bpy.ops.render.render(write_still=True)
    for sign in (-1,1):
        study['pose'](.4)
        cam.location=(sign*.78,-1.1,.45)
        cam.rotation_quaternion=(Vector((0,0,.161))-cam.location).to_track_quat('-Z','Y')
        scene.render.filepath=str(out/(tag+'_Boot'+str(sign)+'.png'))
        bpy.ops.render.render(write_still=True)
out=Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False)
render('Before')
for n in (76,315):scan4(n,'bef')
inspect4('before4')
boots=runpy.run_path(str(root/'body_boot.py'))
boots['apply'](obs,root)
mapping,dots=apply(obs)
np.savez_compressed(out/'Seam04.npz',**mapping)
(out/'angles.json').write_text(json.dumps(dots,indent=2)+'\n')
print('adjusted',len(mapping['vertices']),len(mapping['faces']),min(dots.values()))
render('After')
inspect4('after4')
for n in (76,315,323):scan4(n,'after4_')
