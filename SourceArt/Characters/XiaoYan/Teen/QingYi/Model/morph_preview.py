import bpy as B,math,sys
from pathlib import Path
from mathutils import Vector as V
D=Path(__file__).parent
s=B.context.scene
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.max_bounces=2;s.cycles.use_denoising=True
s.view_settings.view_transform='Standard'
s.world=B.data.worlds.new('Soft')
s.world.color=(.33,.39,.48)
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,e in [((2,-3,4),222),((-2,-1,2),92),((1,2,3),155)]:
 B.ops.object.light_add(type='AREA',location=pos)
 l=B.context.object;l.data.energy=e;l.data.shape='DISK';l.data.size=2;aim(l,(0,0,1))
B.ops.object.camera_add()
c=s.camera=B.context.object
c.data.type='ORTHO'
s.render.resolution_x=s.render.resolution_y=432
s.render.resolution_percentage=100
for level in [0,.5,1]:
 for o in s.objects:
  if o.type=='MESH' and o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks[1:]:k.value=level
 for n,target,delta,span in [('Blink',(0,-.07,1.56),(0,-2,0),.213),('Fist_L',(.47,-.02,.853),(-1,-1,-.75),.222),('Fist_R',(-.47,-.02,.853),(-1,-.6,-1.6),.222)]:
  c.location=V(target)+V(delta);aim(c,target);c.data.ortho_scale=span
  s.render.filepath=str(D/(n+str(int(level*100))+'.png'))
  B.ops.render.render(write_still=True)

