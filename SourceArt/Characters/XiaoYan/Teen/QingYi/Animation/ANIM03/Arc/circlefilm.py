import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wearcircle import *
api.s=s
api.rig=rig
api.obs=obs
from film import target,cam,copy,grid
target()
post=bpy.data.objects['UE03']
copy.hide_render=True
s.render.resolution_x,s.render.resolution_y=536,448
s.cycles.samples=2
cam.data.ortho_scale=2.57
dest=Path('Saved/Anim03/Arc').resolve()
# Four matched orbit segments. Grid fixed in world relative to the post axis.
def state(i):
    if i<60:return 66,1,146,i/60
    if i<120:return 66,-1,-151,(i-60)/60
    if i<168:return 108,1,122,(i-120)/60
    return 108,-1,-123,(i-168)/60
for i in ([0,16,65,127] if '--probe' in sys.argv else range(216)):
    r,sign,view,t=state(i)
    post.location.y=-r/100
    axis=Matrix.Rotation(math.radians(view),3,'Z')
    center=Vec((0,-.18,.865))
    cam.location=center+axis@Vec((0,-8,2.32))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    yaw=-sign*t*math.pi
    rot=Matrix.Rotation(yaw,3,'Z')
    for col,j,a,o in grid:
        o.hide_render=bool(col)
        if col:continue
        if not a:o.scale.x=6
        o.location=post.location+rot@Vec((.25*j if a else 0,0 if a else .25*j,0))
        o.rotation_euler.z=yaw
    for mode in (1,0):
        path=dest/f'orbit{mode}_{i:03}.png'
        if path.exists():continue
        p=circle(sign,r,t/(.5 if r==66 else .4)%1) if mode else get('RunRight' if sign>0 else 'RunLeft',t*math.pi*r/600%.6)
        dressed(p)
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
