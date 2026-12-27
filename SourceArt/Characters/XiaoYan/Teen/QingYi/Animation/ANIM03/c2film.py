"""Re-render both sides against the selected Ground_JumpB actions, same cameras."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from c2_check import *
assert '--studio' in sys.argv
exec((here/'film.py').read_text('utf8'))
for o in markers:o.hide_render=True
s.render.resolution_x,s.render.resolution_y=576,396
for tag in ('','Prev'):
    for event in ('release','pull'):
        for i in range(31):
            if event=='pull' and i<17:continue
            t=i/60
            frame(tag,t,event)
            m=Vec((0,distance(t),0))
            for pos,o in grid:o.location=pos-m
            for view in ('side','player'):
                path=tmp/f"rib_{tag}_{event}_{view}_{i:02}.png"
                if view=='player':
                    cam.data.type='PERSP'
                    cam.data.angle=math.radians(68)
                    at=Vec((.32,-.40,.84))
                    cam.location=Vec((1.49,2.62,1.62))
                else:
                    cam.data.type='ORTHO'
                    cam.data.ortho_scale=3.1
                    at=Vec((0,0,.88))
                    cam.location=at+Vec((-8,1.1,.81))
                cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
                s.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
