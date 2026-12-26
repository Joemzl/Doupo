import bpy as B, math,sys
from mathutils import Vector as V
from pathlib import Path
s=B.context.scene
D=Path(B.data.filepath).parent
s.render.engine='CYCLES'
s.cycles.samples=5
s.cycles.use_denoising=True
s.cycles.max_bounces=2
s.render.resolution_percentage=100
s.view_settings.view_transform='Standard'
s.world=B.data.worlds.new('Day')
s.world.color=(.44,.48,.55)
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,power,size,color in [((-2,-3,4),240,3,(1,.87,.75)),((3,-2,2),105,3,(.8,.87,1)),((1,2,3),320,2,(.74,.85,1))]:
 B.ops.object.light_add(type='AREA',location=loc)
 l=B.context.object;l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.data.color=color;aim(l,(0,0,1.32))
B.ops.object.camera_add()
c=s.camera=B.context.object
c.data.type='ORTHO'
for name,angle,z,span in [('Portrait',0,1.537,.465),('Right',-38,1.537,.465),('Left',38,1.537,.465),('Front',0,.88,1.9),('Side',90,.88,1.9),('Back',180,.88,1.9)]:
 if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:continue
 a=math.radians(angle)
 c.location=(3*math.sin(a),-3*math.cos(a),z);aim(c,(0,0,z))
 c.data.ortho_scale=span
 s.render.resolution_x=800 if span>1 else 660
 s.render.resolution_y=1152 if span>1 else 720
 s.render.filepath=str(D/(name+'.png'))
 B.ops.render.render(write_still=True)
