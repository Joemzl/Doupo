"""Render directly from the two source meshes. Approximate cool key, no engine post effects."""
from pathlib import Path
from math import radians,sin,cos
from mathutils import Vector as V
import bpy as b,sys
D=Path(__file__).resolve().parent
tmp=Path.cwd()/'Saved'/'QY04'
tmp.mkdir(exist_ok=True,parents=True)
for ver in ('03','04'):
 if '--' in sys.argv and 'fast' in sys.argv and ver=='03':continue
 b.ops.wm.open_mainfile(filepath=str(D.parent/('V'+ver)/('XiaoYan_Teen_QingYi_v'+ver+'.blend')))
 s=b.context.scene
 s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.max_bounces=2;s.cycles.use_denoising=True
 s.view_settings.view_transform='Standard'
 s.world=b.data.worlds.new('Night');s.world.color=(.093,.151,.239)
 # Match TA's constant-colour transfer, without source-only emissive highlights.
 for m in b.data.materials:
  if not m.node_tree:continue
  p=m.node_tree.nodes.get('Principled BSDF')
  if p:
   p.inputs['Emission Strength'].default_value=0
   p.inputs['Specular IOR Level'].default_value=.075
   p.inputs['Roughness'].default_value=.76
 def aim(o,pt):o.rotation_euler=(V(pt)-o.location).to_track_quat('-Z','Y').to_euler()
 for pos,e,col,size in [((-2,-4,2.7),196,(1,.93,.89),4),((2,-2,3),78,(.58,.76,1),3),((1,3,4),247,(.38,.66,1),3)]:
  b.ops.object.light_add(type='AREA',location=pos)
  l=b.context.object;l.data.energy=e;l.data.color=col;l.data.size=size;aim(l,(0,0,1.45))
 b.ops.object.camera_add()
 c=s.camera=b.context.object
 s.render.resolution_percentage=100
 for name,a,z,span,w,h,val in [('Face',0,1.495,.553,560,640,0),('Turn',36,1.5,.545,560,640,0),('Back',162,1.361,.885,520,640,0),('Blink',0,1.56,.229,476,260,1),('Fist',-48,.847,.244,420,380,1),('Mid',0,1.355,1.016,516,610,0)]:
  if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:continue
  for o in s.objects:
   if o.type=='MESH' and o.data.shape_keys:
    for k in o.data.shape_keys.key_blocks[1:]:k.value=val
  p=V((.47 if name=='Fist' else 0,-.04,z))
  c.location=p+V((sin(radians(a)),-cos(radians(a)),.035))*1.2
  aim(c,p);c.data.lens=43.2/span
  s.render.resolution_x=w;s.render.resolution_y=h
  s.render.filepath=str(tmp/(name+ver+'.png'))
  b.ops.render.render(write_still=True)
