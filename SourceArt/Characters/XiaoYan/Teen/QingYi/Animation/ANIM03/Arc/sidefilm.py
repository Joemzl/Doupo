import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sidecheck import *
api.s=s
api.rig=rig
api.obs=obs
from film import camera,cam,grid,copy
s.render.resolution_x,s.render.resolution_y=1004,410
for j in range(72):
    t=j%36/30
    sign=1 if j<36 else -1
    theta=174
    phi=-24
    scale=5.26
    axis=Matrix.Rotation(math.radians(theta),3,'Z')
    camera(scale,theta,phi,1.65,.87)
    for col,k,a,o in grid:
        angle=math.radians(theta if col==0 else phi)
        step=Vec((sign*t*6,0,0))
        relative=Matrix.Rotation(-angle,3,'Z')@step
        x=k*.4+relative.x%1.6
        o.hide_render=False
        o.rotation_euler.z=math.radians(theta)
        if a:o.hide_render=abs(x)>=scale*.25-.01
        else:o.scale.x=scale*.25-.008
        o.location=axis@Vec((scale*.5*col+(x if a else 0),0 if a else k*.4+relative.y%1.6,0))
    for k in (0,1):
        dressed(free(k,sign,t/(.4 if k else .6)%1))
        s.render.filepath=str(Path('Saved/Anim03/Arc').resolve()/f'fast{k}_{j:03}.png')
        bpy.ops.render.render(write_still=True)
