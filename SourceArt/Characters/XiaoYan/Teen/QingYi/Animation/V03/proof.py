"""Re-sample old/new as 17 TA intervals, then apply the same R9 55 ms entry blend."""
import sys,bpy,runpy,hashlib,json,csv,math
from pathlib import Path
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent))
from hands import value
from beats import smooth
s=bpy.context.scene
rig=s.objects['Armature']
P=rig.pose.bones
ad=rig.animation_data
tmp=Path('Saved/anim/r9').resolve()
tmp.mkdir(parents=True,exist_ok=True)
def dep(team,rel):
 p=here.parents[1]/rel
 return p if p.exists() else (Path('..')/team/p.relative_to(Path.cwd())).resolve()
new={a.name:a for a in bpy.data.actions}
src=here.parent/'V02/XiaoYan_Teen_QingYi_ANIM02_v02.blend'
with bpy.data.libraries.load(str(src)) as (available,targets):
 names=list(available.actions)
 targets.actions=names[:]
old=dict(zip(names,targets.actions))
assert len(new)==8 and new.keys()==old.keys()
def curves(a):
 return {(f.data_path,f.array_index):[(tuple(k.co),k.interpolation) for k in f.keyframe_points] for f in a.layers[0].strips[0].channelbag(a.slots[0]).fcurves}
for name,a in new.items():
 assert dict(a.items())==dict(old[name].items())
 if name!='A_QY_Dodge':assert curves(a)==curves(old[name])
def bake(action):
 ad.action=action
 ad.action_slot=action.slots[0]
 frames=[]
 for i in range(18):
  f=1+i*.28*60/17
  s.frame_set(int(f),subframe=f%1)
  frames.append([(b.rotation_quaternion.copy(),b.location.copy()) for b in P])
 return frames
clips={'v02':bake(old['A_QY_Dodge']),'v03':bake(new['A_QY_Dodge'])}
ad.action=None
model=dep('ART-26','Model/V03/XiaoYan_Teen_QingYi_v03.blend')
assert hashlib.sha256(model.read_bytes()).hexdigest().startswith('b20aa8a1')
export=dep('TA-09','Rig/export.py')
assemble=runpy.run_path(str(export))['assemble']
assemble.__globals__['OUT']=tmp
mesh,info=assemble(model,rig)
parts=json.loads((tmp/'parts.json').read_text())
def set_pose(frames,t):
 u=min(17,t/.28*17)
 i=min(16,int(u))
 alpha=smooth(t/.055)
 for b,(q0,p0),(q1,p1),(q,p) in zip(P,frames[i],frames[i+1],clips['v02'][0]):
  b.rotation_quaternion=q.slerp(q0.slerp(q1,u-i),alpha)
  b.location=p.lerp(p0.lerp(p1,u-i),alpha)
 for k,w in zip(('Fist_L','Fist_R'),value('Dodge',t)):
  mesh.data.shape_keys.key_blocks[k].value=w*alpha
 bpy.context.view_layer.update()
 assert rig.matrix_world==Matrix.Identity(4) and P['root'].matrix_basis==Matrix.Identity(4)
 return mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices

def ids(*prefix):
 return [j for name,(_,lo,hi) in parts.items() if name.startswith(prefix) for j in range(lo,hi)]
def section(*names):
 idx=ids(*names)
 indices={k:i for i,k in enumerate(idx)}
 triangles=[[indices[v] for v in tri.vertices] for tri in mesh.data.loop_triangles if tri.vertices[0] in indices]
 assert triangles
 return lambda vs:BVHTree.FromPolygons([vs[i].co.copy() for i in idx],triangles,all_triangles=True)
areas=dict(hand=('Finger','Thumb','Palm'),head=('Face','Sclera','Iris'),collar=('Collar','Lapel'),boot=('Boot','Sole'),
 tail=('SashTail','SashChevron'),pants=('Trouser','Calf'),ring=('Ring',),neck=('Face','Neck'),hem=('Hem',),
 cuff=('Turnback',),coat=('Tunic',),eyes=('Sclera','Iris'),left=('BootLeg_l','BootTop_l','Sole_l','Shoe_l'),right=('BootLeg_r','BootTop_r','Sole_r','Shoe_r'))
tests=['hand/head','hand/collar','left/right','tail/pants','ring/neck','hem/pants','cuff/coat','collar/eyes','collar/head']
sections={k:section(*v) for k,v in areas.items() if k!='boot'}
soles=[ids('Sole_l'),ids('Sole_r')]
report={'model':hashlib.sha256(model.read_bytes()).hexdigest(),'export':hashlib.sha256(export.read_bytes()).hexdigest()}
with (here/'trajectory.csv').open('w',newline='') as fp:
 out=csv.writer(fp)
 out.writerow(['clip','seconds','back_cm','left_floor_cm','right_floor_cm','ankle_spread_cm','eye_z_cm','min_hand_eye_cm','head_pitch_deg','head_yaw_deg']+tests)
 for version,frames in clips.items():
  rows=[]
  for t in sorted({i/240 for i in range(68)}|{.28}):
   vs=set_pose(frames,t)
   foot=[100*min(vs[j].co.z for j in idx) for idx in soles]
   eyes=sum((vs[j].co.copy() for j in ids('Sclera')),V())/len(ids('Sclera'))
   gap=min((vs[j].co-eyes).length for j in ids('Finger','Thumb','Palm'))*100
   trees={k:fn(vs) for k,fn in sections.items()}
   contacts=[len(trees[k].overlap(trees[v])) for k,v in (x.split('/') for x in tests)]
   gaze=(P['head'].matrix@P['head'].bone.matrix_local.inverted()).to_3x3()@V((0,-1,0))
   row=[t,450*t/.28,*foot,(P['foot_l'].head-P['foot_r'].head).length*100,eyes.z*100,gap,
       math.degrees(math.asin(gaze.z)),math.degrees(math.atan2(gaze.x,-gaze.y)),*contacts]
   rows.append(row)
   out.writerow([version]+[round(x,5) for x in row])
  stats={'peak_min_sole_cm':max(min(r[2:4]) for r in rows),'lowest_cm':min(min(r[2:4]) for r in rows),
   'ankle_spread_peak_cm':max(r[4] for r in rows),'hand_eye_min_cm':min(r[6] for r in rows),
   'pitch_max_deg':max(abs(r[7]) for r in rows),'yaw_max_deg':max(abs(r[8]) for r in rows),
   'frames_over_10cm_60Hz':[i for i,r in enumerate(rows[::4]) if min(r[2:4])>10],
   'intersect_samples':{k:sum(r[9+j]>0 for r in rows) for j,k in enumerate(tests)}}
  print(version,stats)
  report[version]=stats
(here/'checks.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if '--render' in sys.argv:
 exec((here/'render.py').read_text('utf8'))
