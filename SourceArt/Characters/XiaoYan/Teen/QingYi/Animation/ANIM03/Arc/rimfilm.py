import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rimprobe import *
api.s=s
api.rig=rig
api.obs=obs
from film import cam,copy,grid
copy.hide_render=True
s.render.resolution_x,s.render.resolution_y=608,504
s.cycles.samples=2
cam.data.ortho_scale=2.75
dest=Path('Saved/Anim03/Arc').resolve()
index=0
for z,i,job,sg in jobs(30):
    state={}
    prev=z[i-1]
    for j in (range(i,i+15) if job=='wall' else range(i-4,i+16)):
        t=z[j]
        if j<i:dressed(get('Idle',0))
        else:frame(z,i,j,30,job,sg,state)
        a,b=t['face']
        yaw=math.atan2(b,a)-math.atan2(prev['face'][1],prev['face'][0])
        mat=Matrix.Rotation(yaw,3,'Z')
        center=Vec((0,0,.80))
        cam.location=center+mat@Vec((sg*1.7,8,2.3))
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        v=local(t,prev['p'])
        u=mat.inverted()@v
        for col,k,line,o in grid:
            o.hide_render=bool(col)
            if col:continue
            if not line:o.scale.x=6
            o.location=mat@Vec((k*.25+u.x%.25 if line else 0,0 if line else k*.25+u.y%.25,0))
            o.rotation_euler.z=yaw
        s.render.filepath=str(dest/f'rim{index:03}.png')
        if '--trailing' not in sys.argv or (job=='start' and 2<=j-i<=7):
            bpy.ops.render.render(write_still=True)
        index+=1
