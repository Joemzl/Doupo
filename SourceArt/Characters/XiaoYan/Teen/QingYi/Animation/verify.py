"""Reopen saved action file before verification. Metres and seconds, Z up."""
import bpy,sys,runpy,math,json
from pathlib import Path
from mathutils import Vector as V, Matrix as M
from mathutils.geometry import intersect_line_line
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here))
from beats import spec,times,fps
s=bpy.context.scene
rig=s.objects['Armature']
P=rig.pose.bones
src=here.parent/'Rig/rig.py'
if not src.exists():src=Path('../TA-09')/src.relative_to(Path.cwd())
other=runpy.run_path(str(src.resolve()))['build_rig']('CompareOnly')
assert len(other.data.bones)==len(P)==22
for b in rig.data.bones:
 ref=other.data.bones[b.name]
 assert b.matrix_local==ref.matrix_local and (b.parent and b.parent.name)==(ref.parent and ref.parent.name)
assert rig.matrix_world==M.Identity(4) and s.render.fps==fps and len(bpy.data.actions)==8
def gap(a,b):
 p,q=P[a].head.copy(),P[a].tail.copy()
 x,y=P[b].head.copy(),P[b].tail.copy()
 def distance(u,v,w):
  d=w-v
  return (u-v-d*min(1,max(0,(u-v).dot(d)/d.length_squared))).length
 test=[distance(p,x,y),distance(q,x,y),distance(x,p,q),distance(y,p,q)]
 pair=intersect_line_line(p,q,x,y)
 if pair and (pair[0]-p).dot(pair[0]-q)<=0 and (pair[1]-x).dot(pair[1]-y)<=0:
  test.append((pair[0]-pair[1]).length)
 return min(test)
pairs={'hands':('hand_l','hand_r',.09),'legs':('calf_l','calf_r',.09)}
for side in ('_r','_l'):
 for body,rad in [('spine_01',.163),('spine_02',.177),('head',.145),('thigh'+side,.112)]:
  pairs[side+body]=('hand'+side,body,rad)
 pairs[side+'forearm']=('lowerarm'+side,'spine_01',.161)
def vec(v):return [round(float(x),5) for x in v]
def sample(t):
 fr=1+t*fps
 s.frame_set(int(fr),subframe=fr%1)
 assert P['root'].matrix_basis==M.Identity(4)
 assert all(abs(b.length-b.bone.length)<.00001 for b in P)
 return {b.name:b.matrix.copy() for b in P}
res={}
for name,(d,h,r,a,yaw) in spec.items():
 action=bpy.data.actions['A_QY_'+name]
 ad=rig.animation_data
 ad.action=action
 ad.action_slot=action.slots[0]
 assert action.use_fake_user and abs(action.frame_range[1]-1-d*fps)<.0001
 first,last=sample(0),sample(d)
 seam=max(abs(v) for n in first for row in (first[n]-last[n]) for v in row)
 assert seam<.0001
 clear={k:(99,0) for k in pairs}
 err=0
 peak=0
 previous=None
 points={}
 stamps=sorted(set(times(name)+[i/240 for i in range(int(d*240)+1)]))
 for t in stamps:
  pose=sample(t)
  for k,(u,v,rad) in pairs.items():clear[k]=min(clear[k],(round(gap(u,v)-rad,5),round(t,5)))
  for side,bias in [('_r',0),('_l',.3)]:
   ankle=P['foot'+side].head
   if name=='Run' and (t+bias)%.6<.100001:
    err=max(err,abs(ankle.y+.29-6*((t+bias)%.6)),abs(ankle.z-.088))
   elif name not in ('Run','Dodge'):err=max(err,(ankle-first['foot'+side].translation).length)
  if previous and t-previous[0]>.003:
   peak=max(peak,max((b.tail-previous[1][b.name]).length for b in P)/(t-previous[0]))
  previous=(t,{b.name:b.tail.copy() for b in P})
  if t in [0,h,r,d,.283125]:
   points[str(t)]={side:[vec(P['hand'+side].head),vec(P['hand'+side].tail)] for side in ['_l','_r']}
 hit=points.get(str(h),{}).get('_r' if a==1 else '_l')
 assert err<.002 and min(x[0] for x in clear.values())>=0,(name,err,clear)
 res[name]=dict(samples=len(stamps),duration=d,contact=h,recovery=r,seam=seam,foot_error=err,
                max_tip_speed=peak,clearance=clear,wrists_and_tips=points)
 print(name,len(stamps),'drift mm',round(err*1000,3),'max m/s',round(peak,1),hit,
       {k:v for k,v in clear.items() if v[0]<0})
(Path(bpy.data.filepath).parent/'verification.json').write_text(json.dumps(res,indent=2)+'\n','utf8')
