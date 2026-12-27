import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from impulse import *
from wearcircle import dressed,api,rig,s,obs
import impulse
impulse.P=rig.pose.bones
api.s=s
api.rig=rig
api.obs=obs
import re
from film import camera,target,cam,grid,copy
f=Path('../CL-12/Saved/CL12/Wear2/Full.log')
clock={int(i):float(t) for i,t in re.findall(r'M1Sample frame=(\d+) round=\d+ t=([\d.]+)',f.read_text('utf8',errors='ignore'))}
target()
post=bpy.data.objects['UE03']
s.render.resolution_x,s.render.resolution_y=944,348
frames=[*(range(784,833)),*(range(862,881))]
dir=Path('Saved/Anim03/Arc').resolve()
for j,n in enumerate(frames):
    i=1 if n<798 else 2 if n<814 else 3 if n<861 else 4
    h=[.32,.780,.1+.95+.32,.933333333][i-1]
    dt=clock[n]-h
    # Use the combat clock; rear release starts after slow hit-stop ticks.
    if '--pre' in sys.argv and not (-prep[i-1]<=dt<0):continue
    d=[32,26,16,50][i-1]
    gap=gaps[i-1]
    distance=gap+(d if dt<0 else 0)
    p,g=source(i,gap,dt)
    a=[783,798,814,861][i-1]
    age=clock[n]-clock[a-1]
    if age<.085:
        if i==1:old=get('Idle',.1)
        elif i==4:old=get('Pull',.383125)
        else:old=source(i-1,gaps[i-2],clock[a-1]-[.32,.78][i-2])[0]
        p=blend(old,p,ease(age/.085))
    scale=7.5 if i==4 else 6.06
    theta=90
    phi=-127
    camera(scale,theta,phi,1.2,.80)
    # fixed per-take camera, same world post in each view
    post.location.y=-distance*.01
    axis=Matrix.Rotation(math.radians(theta),3,'Z')
    bias=Vec((0,(-.89 if i==4 else -.43)-.01*(distance-(170 if i==4 else 66)),0))
    cam.location+=bias
    copy.location+=bias-copy.rotation_euler.to_matrix()@bias
    for col,k,ax,o in grid:
        if ax or abs(k)>5:continue
        o.hide_render=False
        o.scale.x=scale*.248
        o.rotation_euler.z=math.radians(theta)
        o.location=axis@Vec((scale*.5*col,k*.22,0))+bias
    for mode in (0,1):
        path=dir/f'push{mode}_{j:03}.png'
        dressed(p,g)
        if mode==1:
            q=legs(p,i,dt,d)
            if q==p:
                import shutil
                shutil.copyfile(dir/f'push0_{j:03}.png',path)
                continue
            dressed(q,g)
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
