"""Run on Travel blend, loading the original forward run by reference. No UE writes."""
import sys,runpy,hashlib,json,bpy,math,csv
from pathlib import Path
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
tmp=here/'_work'
tmp.mkdir(exist_ok=True)
def dep(team,rel):
 p=here.parents[1]/rel
 return p if p.exists() else (Path('..')/team/p.relative_to(Path.cwd())).resolve()
model=dep('ART-26','Model/V04/XiaoYan_Teen_QingYi_v04.blend')
export=dep('TA-09','Rig/export.py')
api=runpy.run_path(str(export))
api['assemble'].__globals__['OUT']=tmp
s=bpy.context.scene
rig=s.objects['Armature']
P=rig.pose.bones
ad=rig.animation_data
assert len(P)==22 and len(bpy.data.actions)==3
compare=api['API']['build_rig']('VerifyOnly')
for b in rig.data.bones:
 ref=compare.data.bones[b.name]
 assert b.matrix_local==ref.matrix_local and (b.parent and b.parent.name)==(ref.parent and ref.parent.name)
bpy.data.objects.remove(compare,do_unlink=True)
with bpy.data.libraries.load(str(here.parent/'V03/XiaoYan_Teen_QingYi_ANIM02_v03.blend')) as (src,dst):
 dst.actions=['A_QY_Run']
def bake(clip):
 a=bpy.data.actions['A_QY_Run'+clip]
 ad.action=a
 ad.action_slot=a.slots[0]
 assert abs(a['duration_s']-.6)<1e-6 and tuple(a.frame_range)==(1.,37.)
 if clip:
  for c in a.layers[0].strips[0].channelbag(a.slots[0]).fcurves:
   assert len(c.keyframe_points)==37
 frames=[]
 for i in range(37):
  s.frame_set(i+1)
  frames.append([(b.rotation_quaternion.copy(),b.location.copy()) for b in P])
 for (a,p),(b,q) in zip(frames[0],frames[-1]):
  assert abs(abs(a.dot(b))-1)<1e-5 and (p-q).length<1e-6
 return frames
dirs={'Left':V((1,0,0)),'Right':V((-1,0,0)),'Back':V((0,1,0)),'Forward':V((0,-1,0))}
clips={k:bake('' if k=='Forward' else k) for k in dirs}
ad.action=None
assert hashlib.sha256(model.read_bytes()).hexdigest().startswith('b117d827')
mesh,info=api['assemble'](model,rig)
for k in ['Fist_L','Fist_R']:mesh.data.shape_keys.key_blocks[k].value=.58
parts=json.loads((tmp/'parts.json').read_text())
def ids(*prefix):
 return [j for name,(_,lo,hi) in parts.items() if name.startswith(prefix) for j in range(lo,hi)]
def section(*names):
 idx=ids(*names)
 indices={k:i for i,k in enumerate(idx)}
 triangles=[[indices[v] for v in tri.vertices] for tri in mesh.data.loop_triangles if tri.vertices[0] in indices]
 assert triangles,names
 return lambda vs:BVHTree.FromPolygons([vs[i].co.copy() for i in idx],triangles,all_triangles=True)
areas=dict(hand=('Finger','Thumb','Palm'),head=('Face','Sclera','Iris','Collar'),tail=('SashTail','SashChevron'),
 pants=('Trouser','Calf'),ring=('Ring',),neck=('Face','Neck'),hem=('Hem',),cuff=('Turnback',),coat=('Tunic',),
 left=('BootLeg_l','BootTop_l','Sole_l','Shoe_l','Calf_l'),right=('BootLeg_r','BootTop_r','Sole_r','Shoe_r','Calf_r'))
tests=['left/right','tail/pants','hem/pants','cuff/coat','ring/neck','hand/head']
sections={k:section(*v) for k,v in areas.items()}
soles=[ids('Sole_r'),ids('Sole_l')]
def pose(a,b,weight,index):
 j=int(index)
 u=index-j
 for idx,(bone,x,y) in enumerate(zip(P,clips[a][j],clips[b][j])):
  q=x[0].slerp(y[0],weight)
  p=x[1].lerp(y[1],weight)
  if u:
   x1,y1=clips[a][j+1][idx],clips[b][j+1][idx]
   q=q.slerp(x1[0].slerp(y1[0],weight),u)
   p=p.lerp(x1[1].lerp(y1[1],weight),u)
  bone.rotation_quaternion=q
  bone.location=p
 bpy.context.view_layer.update()
 assert rig.matrix_world==Matrix.Identity(4) and P['root'].matrix_basis==Matrix.Identity(4)
 return mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices

def check(a,b,weight,full):
 travel=dirs[a].lerp(dirs[b],weight)
 direction=travel.normalized()
 hits={k:[] for k in tests}
 diag=a!=b
 div=2 if full else 1
 low,high,slip,faster,ankles,head,reach=[],[],[],[],[],[],[]
 for tick in range(36*div+1):
  i=tick/div
  vs=pose(a,b,weight,i)
  z=[min(vs[j].co.z for j in idx)*100 for idx in soles]
  low.append(min(z))
  ankles.append(100*(P['foot_l'].head-P['foot_r'].head).length)
  look=(P['head'].matrix@P['head'].bone.matrix_local.inverted()).to_3x3()@V((0,-1,0))
  head.append(math.degrees(math.atan2(look.x,-look.y)))
  for side in ['_l','_r']:
   foot=P['foot'+side]
   assert abs((P['calf'+side].tail-foot.head).length)<.0001
   reach.append((P['thigh'+side].head-foot.head).length)
  phase=i%18
  if phase<=6:
   foot_index=int(i//18)%2
   foot=P['foot_r' if not foot_index else 'foot_l'].head.copy()
   if phase==0:base=foot
   move=foot-base
   move.z=0
   high.append(z[foot_index])
   slip.append(100*(move+direction*(phase*.1)).length)
   faster.append(100*(move+travel*(phase*.1)).length)
  if tick%div==0 or '--extra' in sys.argv:
   keys=sections if full else {k:sections[k] for k in ('left','right','tail','pants')}
   trees={k:fn(vs) for k,fn in keys.items()}
   for pair in tests if full else tests[:2]:
    x,y=pair.split('/')
    if trees[x].overlap(trees[y]):hits[pair].append(int(i)+1)
  if full:out.writerow([a,b,weight,1+i,*[round(x,4) for x in (*z,ankles[-1],head[-1])]])
 vals=[min(low),max(high),max(slip),max(faster),min(ankles),max(map(abs,head)),max(reach)*100]
 print(a,b,weight,[round(x,2) for x in vals],{k:v for k,v in hits.items() if v},flush=True)
 return dict(floor_cm=min(low),support_height_cm=max(high),slide_cm=max(slip),rate_corrected_slide_cm=max(faster),
  rate=1/travel.length,ankle_distance_cm=min(ankles),head_yaw_deg=max(map(abs,head)),reach_cm=max(reach)*100,hits=hits)
if '--extra' in sys.argv:
 hits={}
 with (tmp/'extra.csv').open('w',newline='') as fp:
  out=csv.writer(fp)
  for a in ['Forward','Back']:
   for b in ['Left','Right']:
    for w in (.125,.375,.625,.875):
     hits[f'{a}-{b}-{w}']=check(a,b,w,True)['hits']
 (here/'intermediate.json').write_text(json.dumps(hits,indent=2)+'\n','utf8')
elif '--offsets' in sys.argv:
 exec((here/'offsets.py').read_text('utf8'))
elif '--render' in sys.argv:
 exec((here/'render.py').read_text('utf8'))
else:
 full='--quick' not in sys.argv
 report={'model':hashlib.sha256(model.read_bytes()).hexdigest(),'export':hashlib.sha256(export.read_bytes()).hexdigest()}
 with ((here if full else tmp)/'support.csv').open('w',newline='') as fp:
  out=csv.writer(fp)
  out.writerow(['first','second','weight','frame','right_cm','left_cm','ankle_distance_cm','yaw_deg'])
  for a in dirs:report[a]=check(a,a,0,full)
  for a in ['Forward','Back']:
   for b in ['Left','Right']:
    for w in (.25,.50,.75):report[f'{a}-{b}-{w}']=check(a,b,w,full)
 ((here if full else tmp)/'checks.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
