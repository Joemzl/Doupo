"""Compare R4 first pass with the new clip on closed hands and ENV-02 triangles."""
import sys,bpy,csv,hashlib,struct,json,math,runpy
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q, Matrix as M
from mathutils.bvhtree import BVHTree
import numpy as np
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent))
from beats import spec
def resource(team,path):
 p=here.parents[1]/path
 return p if p.exists() else Path('..')/team/p.relative_to(Path.cwd())
glb=Path('../ENV-02/Saved/Stage031859/Input/SM_TrainingTarget.glb')
if '--' in sys.argv:glb=Path(sys.argv[sys.argv.index('--')+1])
blob=glb.read_bytes()
assert hashlib.sha256(blob).hexdigest()=='7e74c11160fc3ca3a4460dda1f2326098c387a6f1532d8a409df96a2fa0a84cb'
n=struct.unpack_from('<I',blob,12)[0]
doc=json.loads(blob[20:20+n])
def buf(i,dtype):
 a=doc['accessors'][i]
 v=doc['bufferViews'][a['bufferView']]
 return np.frombuffer(blob,dtype,offset=28+n+v['byteOffset'],count=a['count']*(3 if a['type']=='VEC3' else 1))
# GLB x,z,y -> UE x,y,z -> yaw +90 with player facing world -Y.
xyz=buf(0,'<f4').reshape((-1,3))[:,[0,2,1]]*[-100,-100,100]
tri=buf(-1,'<u4').reshape((-1,3))
tree=BVHTree.FromPolygons(xyz.tolist(),tri.tolist(),all_triangles=True)
s=bpy.context.scene
rig=s.objects['Armature']
P=rig.pose.bones
oldpath=here.parent/'XiaoYan_Teen_QingYi_ANIM02.blend'
clips={'v02':{a.name:a for a in bpy.data.actions}}
with bpy.data.libraries.load(str(oldpath)) as (src,dst):
 names=list(src.actions)
 dst.actions=names[:]
clips['v01']=dict(zip(names,dst.actions))
assert len(clips['v01'])==len(clips['v02'])==8
for name,old in clips['v01'].items():
 new=clips['v02'][name]
 assert all(new[k]==old[k] for k in ('duration_s','contact_s','recover_s'))
 if 'Punch' not in name:
  def keys(action):
   return {(c.data_path,c.array_index):[tuple(k.co) for k in c.keyframe_points] for c in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves}
  assert keys(new)==keys(old)
skin=runpy.run_path(str(resource('TA-09','Rig/export.py').resolve()))['skin']
hands={}
for rev,rel in [('v02','Model/XiaoYan_Teen_QingYi_v02.blend'),('v03','Model/V03/XiaoYan_Teen_QingYi_v03.blend')]:
 model=resource('ART-26',rel).resolve()
 digest=hashlib.sha256(model.read_bytes()).hexdigest()
 print(rev,digest)
 assert digest.startswith('b20aa8a1' if rev=='v03' else '3ffe17cd')
 with bpy.data.libraries.load(str(model)) as (src,dst):
  dst.objects=[n for n in src.objects if n.startswith(('Palm','Finger','Thumb','Nail','Knuckle'))]
 for o in dst.objects:bpy.context.collection.objects.link(o)
 bpy.context.view_layer.update()
 for side in ('_l','_r'):
  points=[]
  for o in dst.objects:
   if o.get('bone')!='hand'+side:continue
   shape=o.data.shape_keys and o.data.shape_keys.key_blocks.get('Fist'+side.upper())
   for v in o.data.vertices:
    base=o.matrix_world@v.co
    co=o.matrix_world@shape.data[v.index].co if shape else base
    points.append((co,skin(o.name,o['bone'],base)))
  hands[rev,side]=points
  assert len(points)>=670
 for o in dst.objects:bpy.data.objects.remove(o,do_unlink=True)

def bake(action,d):
 ad=rig.animation_data
 ad.action=action
 ad.action_slot=action.slots[0]
 steps=round(d*60)
 frames=[]
 for i in range(steps+1):
  f=1+60*d*i/steps
  s.frame_set(int(f),subframe=f%1)
  frames.append({b.name:(b.rotation_quaternion.copy(),b.location.copy()) for b in P})
 return frames

def evaluated(frames,t,d):
 f=t/d*(len(frames)-1)
 i=int(f)
 mats={}
 for b in P:
  q,v=frames[i][b.name]
  q1,v1=frames[i+1][b.name]
  local=M.LocRotScale(v.lerp(v1,f-i),q.slerp(q1,f-i),V((1,1,1)))
  parent=mats[b.parent.name] if b.parent else M.Identity(4)
  mats[b.name]=parent@b.bone.matrix_local@local@b.bone.matrix_local.inverted()
 return mats

def report(mats,rev,side,age):
 sw=max(0,age-.075)
 tilt=math.sin(sw*38)*math.exp(-10*sw)*1.6 if sw<.33 else 0
 inv=Q((0,1,0),-math.radians(tilt))
 axis=inv@V((1,0,0))
 front=-999
 gap=999
 for co,weights in hands[rev,side]:
  p=sum(((mats[n]@co)*w for n,w in weights.items()),V())
  f,l,z=-p.y*100,-p.x*100,p.z*100
  if f>front:front,lat,height=f,l,z
  start=inv@V((-108,l,z))
  impact=tree.ray_cast(start,axis,155)[0]
  if impact is not None:gap=min(gap,(impact-start).length-f)
 shoulder,elbow,wrist=[mats[k+side]@P[k+side].bone.head_local for k in ('upperarm','lowerarm','hand')]
 flex=math.degrees((elbow-shoulder).angle(wrist-elbow))
 return [round(x,3) for x in (front,height,lat,gap,tilt,-100*shoulder.y,flex)]

with (here/'R4.csv').open('w',newline='') as fp:
 writer=csv.writer(fp)
 writer.writerow('clip,model,punch,clock,frame,real_after_s,combat_s,forward_cm,z_cm,right_cm,gap_cm,rock_deg,shoulder_cm,elbow_flex_deg'.split(','))
 for version,actions in clips.items():
  for j,stop in enumerate([.04,.05,.08],1):
   name='Punch'+str(j)
   d,h,r,sign,_=spec[name]
   frames=bake(actions['A_QY_'+name],d)
   for mode in ('30Hz','60Hz','R4','120Hz'):
    for step in range(23 if mode=='120Hz' else 4):
     age=step/(120 if mode=='120Hz' else 60 if mode=='60Hz' else 30)
     if mode=='R4':age+=[.013333,0,.013333][j-1]
     t=h+age-.95*min(age,stop)
     mats=evaluated(frames,t,d)
     for rev in ['v02','v03']:
      result=report(mats,rev,'_l' if sign<0 else '_r',age)
      writer.writerow([version,rev,j,mode,step,round(age,6),round(t,6),*result])
      if rev=='v03' and mode=='30Hz':print(version,j,step,result)
