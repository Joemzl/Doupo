"""Side camera, fully closed hands, 108 cm spacing. No shared source writes."""
import bpy,sys,runpy,json,struct,math
import numpy as np
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from beats import spec
from hands import value
tmp=Path('Saved/anim/r4').resolve()
tmp.mkdir(exist_ok=True,parents=True)
target=Path('../ENV-02/Saved/Stage031859/Input/SM_TrainingTarget.glb')
if '--' in sys.argv:target=Path(sys.argv[sys.argv.index('--')+1])
def dep(tree,path):
 p=here.parents[1]/path
 return p if p.exists() else (Path('..')/tree/p.relative_to(Path.cwd())).resolve()
s=bpy.context.scene
rig=s.objects['Armature']
new={a.name:a for a in bpy.data.actions}
with bpy.data.libraries.load(str(here.parent/'XiaoYan_Teen_QingYi_ANIM02.blend')) as (src,dst):
 names=list(src.actions)
 dst.actions=names[:]
old=dict(zip(names,dst.actions))
assemble=runpy.run_path(str(dep('TA-09','Rig/export.py')))['assemble']
assemble.__globals__['OUT']=tmp
body,info=assemble(dep('ART-26','Model/V03/XiaoYan_Teen_QingYi_v03.blend'),rig)
blob=target.read_bytes()
n=struct.unpack_from('<I',blob,12)[0]
doc=json.loads(blob[20:20+n])
def buf(i,dtype,size):
 a=doc['accessors'][i]
 view=doc['bufferViews'][a['bufferView']]
 return np.frombuffer(blob,dtype,offset=28+n+view['byteOffset'],count=a['count']*size).reshape(-1,size)
verts=buf(0,'<f4',3)[:,[2,0,1]]
tris=buf(-1,'<u4',1).reshape(-1,3)
geo=bpy.data.meshes.new('R4_Post')
geo.from_pydata(verts.tolist(),[],tris.tolist())
geo.update()
color=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
color.data.foreach_set('color',buf(3,'<f4',4).ravel().copy())
geo.color_attributes.active_color=color
post=bpy.data.objects.new('R4_Post',geo)
s.collection.objects.link(post)
post.location=(0,-1.08,0)
s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=512
s.render.resolution_y=512
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.display.render_aa='16'
sh=s.display.shading
sh.color_type='VERTEX'
sh.show_specular_highlight=False
sh.show_cavity=True
sh.cavity_type='WORLD'
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Proof')
s.world.color=(.36,.43,.49)
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=1.95
cam.location=(-6,.82,1.72)
cam.rotation_euler=(Vector((0,-.515,.875))-cam.location).to_track_quat('-Z','Y').to_euler()
for j in (1,2,3):
 name='Punch'+str(j)
 h=spec[name][1]
 for tag,clips in [('a',old),('b',new)]:
  a=clips['A_QY_'+name]
  ad=rig.animation_data
  ad.action=a
  ad.action_slot=a.slots[0]
  f=1+h*60
  s.frame_set(int(f),subframe=f%1)
  for key,weight in zip(['Fist_L','Fist_R'],value(name,h)):
   body.data.shape_keys.key_blocks[key].value=weight
  s.render.filepath=str(tmp/f'{tag}{j}_Punch{j}.png')
  bpy.ops.render.render(write_still=True)
