"""Contact evidence. Work from deformed hand vertices, never alter a source mesh."""
import sys,bpy,json,runpy,hashlib,math
from pathlib import Path
from mathutils import Vector as V
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from beats import spec
from hands import value
s=bpy.context.scene
rig=s.objects['Armature']
P=rig.pose.bones
model=Path(sys.argv[sys.argv.index('--')+1]).resolve()
export=here.parent/'Rig/export.py'
if not export.exists():export=Path('../TA-09')/export.relative_to(Path.cwd())
skin=runpy.run_path(str(export.resolve()))['skin']
with bpy.data.libraries.load(str(model)) as (src,dst):
 dst.objects=[n for n in src.objects if n.startswith(('Palm','Finger','Thumb'))]
objects=dst.objects
for o in objects:bpy.context.collection.objects.link(o)
bpy.context.view_layer.update()
has_fist=all(any(o.data.shape_keys and 'Fist_'+n in o.data.shape_keys.key_blocks for o in objects) for n in 'LR')
print('closed shapes available',has_fist)
def local(v,scale=1):
 return [round(f*scale,3) for f in (-v.y,-v.x,v.z)]
evidence={'model':model.name,'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'morphs':has_fist,'axis':'forward,right,up','actions':{}}
for name,(d,h,r,a,_) in spec.items():
 t=h or {'Idle':.9,'Run':.15,'Dodge':.14}[name]
 ad=rig.animation_data
 ad.action=bpy.data.actions['A_QY_'+name]
 ad.action_slot=ad.action.slots[0]
 f=1+t*60
 s.frame_set(int(f),subframe=f%1)
 mats={b.name:b.matrix@b.bone.matrix_local.inverted() for b in P}
 result={'seconds':t}
 for side,hand,sign,w in zip(('_l','_r'),('L','R'),(-1,1),value(name,t)):
  bone='hand'+side
  palm=mats[bone].to_3x3()@V((.8660254*sign,0,-.5))
  vec=(P[bone].tail-P[bone].head).normalized()
  sample=dict(weight=w,palm_normal=local(palm),wrist_axis=local(vec),wrist_cm=local(P[bone].head,100))
  points=[]
  for o in objects:
   if o['bone']!=bone:continue
   shape=o.data.shape_keys and o.data.shape_keys.key_blocks.get('Fist_'+hand)
   for v in o.data.vertices:
    base=o.matrix_world@v.co
    co=o.matrix_world@v.co.lerp(shape.data[v.index].co,w) if shape else base
    weights=skin(o.name,bone,base)
    pos=sum(((mats[k]@co)*factor for k,factor in weights.items()),V())
    points.append((o.name,pos))
  sample['mesh_tip_cm']=local(min(p.y for _,p in points)*V((0,1,0)),100)[0]
  if a==sign:
   test=points if has_fist or name=='Pull' else [(n,p) for n,p in points if n.startswith('Palm')]
   tip=min((p for _,p in test),key=lambda v:v.y)
   sample['contact_cm']=local(tip,100)
   sample['gap_cm']={str(d):round(min(math.hypot(p.x*100,p.y*100+d) for _,p in test)-26,2) for d in [66,108,136]}
   print(name,hand,sample['contact_cm'],sample['gap_cm'])
  result[hand]=sample
 evidence['actions'][name]=result
(here/'contacts.json').write_text(json.dumps(evidence,indent=2)+'\n','utf8')
