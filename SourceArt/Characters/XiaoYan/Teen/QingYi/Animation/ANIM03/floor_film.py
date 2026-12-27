"""CPU. Same lens, A/B first impulse then cardinal starts and attack links."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground_check import *
exec((here/'film.py').read_text('utf8'))
for o in markers:o.hide_render=True
s.cycles.samples=3
s.render.resolution_x,s.render.resolution_y=600,504
cam.data.type='ORTHO'
for name,count in [('JumpB',46),('JumpA',8),('Run',40),('RunLeft',40),('RunRight',40),('RunBack',40),('Punch',48),('Pair',40)]:
    for i in range(count):
        path=tmp/f'floor_{name}_{i:02}.png'
        if path.exists() and '--redo' not in sys.argv:continue
        high=name.startswith('Jump')
        t=i/(60 if high else 30)
        if high:
            frames=baked['Jump']
            if name=='JumpA':baked['Jump']=prev
            vs,m=play('Jump',t)
            baked['Jump']=frames
        elif name in dirs:
            vs,m=sprint(name,t)
        elif name=='Punch':
            if t<.66:chain('Punch1','Punch2',t,.34)
            else:chain('Punch2','Punch3',t-.34,.32)
            m=Vec((0,-.32*clamp(t/.22)-.26*clamp((t-.34)/.2)-.42*clamp((t-.66)/.32),0))
        else:
            chain('Pull','Burst',t,.383125)
            m=Vec((0,-.5*clamp((t-.383125)/.28),0))
        floor.location.z=-.052-m.z
        for p,o in grid:o.location=p-m
        cam.data.ortho_scale=3.59 if high else 2.57
        at=Vec((0,0,1.37 if high else .87))-Vec((0,0,m.z))
        cam.location=at+(Vec((-2,8,1.35)) if name in ('RunLeft','RunRight') else Vec((-8,-1.5 if name in ('Punch','Pair') else .85,1.05)))
        cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
