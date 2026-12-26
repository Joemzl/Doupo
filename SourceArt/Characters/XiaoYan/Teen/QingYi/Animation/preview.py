"""Offscreen proof on ART-26 mesh. Never saves the model, rig, UE files or preferences."""
import bpy,sys,runpy,hashlib,json
from mathutils import Vector
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from beats import spec,curve
from hands import value
tmp=Path('Saved/anim').resolve()
tmp.mkdir(parents=True,exist_ok=True)
def dep(team,rel):
 p=here.parent/rel
 return p if p.exists() else (Path('..')/team/p.relative_to(Path.cwd())).resolve()
export=dep('TA-09','Rig/export.py')
model=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert model.is_file()
s=bpy.context.scene
rig=s.objects['Armature']
assemble=runpy.run_path(str(export))['assemble']
assemble.__globals__['OUT']=tmp
# A review model may be saved at full expression. Reset only a temporary copy.
with bpy.data.libraries.load(str(model)) as (src,dst):
 dst.objects=list(src.objects)
neutral=tmp/'neutral.blend'
for o in dst.objects:
 if o.type=='MESH' and o.data.shape_keys:
  for k in o.data.shape_keys.key_blocks[1:]:k.value=0
bpy.data.libraries.write(str(neutral),set(dst.objects))
for o in dst.objects:bpy.data.objects.remove(o,do_unlink=True)
mesh,info=assemble(neutral,rig)
parts=json.loads((tmp/'parts.json').read_text('utf8'))
# Preview only. Map ART-26 deltas into the transient merged mesh when
# the selected TA-09 exporter has not yet assembled morphs itself.
morphs=['Fist_L','Fist_R','Blink']
if not mesh.data.shape_keys:
 mesh.shape_key_add(name='Basis')
 with bpy.data.libraries.load(str(model)) as (src,dst):
  dst.objects=list(parts)
 for key in morphs:
  shape=mesh.shape_key_add(name=key,from_mix=False)
  count=0
  for o in dst.objects:
   if not o.data.shape_keys or key not in o.data.shape_keys.key_blocks:continue
   start,end=parts[o.name][1:]
   assert end-start==len(o.data.vertices)
   for j,vert in enumerate(o.data.shape_keys.key_blocks[key].data):
    shape.data[start+j].co+=o.matrix_world.to_3x3()@(vert.co-o.data.vertices[j].co)
   count+=1
  assert count>0
s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=512
s.render.resolution_y=560
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.display.render_aa='8'
sh=s.display.shading
sh.color_type='VERTEX'
sh.light='STUDIO'
sh.show_specular_highlight=False
sh.show_cavity=True
sh.cavity_type='WORLD'
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Studio')
s.world.color=(.32,.395,.475)
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2.12
def shot(k,x,y):
 cam.location=(x,y,1.57)
 cam.rotation_euler=(Vector((0,-.13,.85))-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(tmp/(k+'.png'))
 bpy.ops.render.render(write_still=True)
def frame(t):
 weights=(*value(name,t),curve(t,[(0,0),(2.38,0),(2.44,1),(2.53,0)]) if name=='Idle' else 0)
 for k,w in zip(morphs,weights):mesh.data.shape_keys.key_blocks[k].value=w
 f=1+t*60
 s.frame_set(int(f),subframe=f%1)
evidence={'sources':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (model,export)},'shape':info,'actions':{}}
for i,(name,(d,h,r,sign,_)) in enumerate(spec.items()):
 ad=rig.animation_data
 ad.action=bpy.data.actions['A_QY_'+name]
 ad.action_slot=ad.action.slots[0]
 key=h or {'Idle':.9,'Run':.15,'Dodge':.14}[name]
 frame(key)
 shot(f'{i+1}_A_QY_{name}',-4 if sign>=0 else 4,-5)
 shot(f'side{i}',-7,0)
 def vertices(prefix):
  return [j for name,(b,start,end) in parts.items() if b.startswith(prefix) for j in range(start,end)]
 def coords(ids):
  verts=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
  return [verts[j].co.copy() for j in ids]
 result={'t':key}
 if h:
  hand=coords(vertices('hand_r' if sign==1 else 'hand_l'))
  result['frontmost_hand_m']=list(min(hand,key=lambda v:v.y))
 feet=vertices('foot')
 floor=[]
 for j in range(round(d*60)+1):
  frame(min(j/60,d))
  floor.append(min(v.z for v in coords(feet)))
 if name=='Run':print('RUN_FLOOR',[(i,round(z*1000,1)) for i,z in enumerate(floor) if z<-.0001])
 result['min_sole_z']=min(floor)
 result['max_sole_z']=max(floor)
 evidence['actions'][name]=result
 if '--video' in sys.argv:
  for j in range(round(d*30)):
   frame(j*d/round(d*30))
   shot(f'{name}{j:03}a',-4 if sign>=0 else 4,-5)
   shot(f'{name}{j:03}b',-7,0)
(here/'mesh_checks.json').write_text(json.dumps(evidence,indent=2)+'\n','utf8')
