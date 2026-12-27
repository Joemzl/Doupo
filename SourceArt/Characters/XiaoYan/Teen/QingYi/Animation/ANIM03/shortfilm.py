"""CPU study. UE01 geometry, vertex colours, flat work light, no HUD or effects."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shorttest import *
assert '--studio' in sys.argv
exec((here/'film.py').read_text('utf8'))
for o in markers:o.hide_render=True
geo=bpy.data.meshes.new('UE01')
geo.from_pydata(verts.tolist(),[],faces)
geo.update()
postMesh=bpy.data.objects.new('UE01',geo)
s.collection.objects.link(postMesh)
col=geo.color_attributes.new('Color','FLOAT_COLOR','POINT')
col.data.foreach_set('color',np.column_stack((array(2),np.ones(len(verts)))).astype(np.float32).ravel())
geo.materials.append(material('hemp'))
def shot(i,d,view,label):
    if view=='side':
        s.render.resolution_x,s.render.resolution_y=720,480
        cam.data.type='ORTHO'
        at=Vec((0,-.39,1.126))
        cam.data.ortho_scale=1.95
        cam.location=at+Vec((6 if i!=2 else -6,0,.26))
    else:
        s.render.resolution_x,s.render.resolution_y=1536,864
        cam.data.type='PERSP'
        cam.data.angle=math.radians(68)
        near=view=='near'
        pitch=math.radians(11 if near else 14)
        yaw=math.radians(60 if near else 0)
        q=Matrix.Rotation(yaw,3,'Z')
        at=q@Vec((-1,0,1.19) if near else (-.45,0,1.70))
        cam.location=at+(q@Vec((0,math.cos(pitch),math.sin(pitch))))*(3.2 if near else 4.8)
    if '--combo' in sys.argv and view=='near':s.render.resolution_x,s.render.resolution_y=960,540
    cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
    postMesh.location.y=-d/100
    s.render.filepath=str(tmp/f'short_{label}_{view}.png')
    bpy.ops.render.render(write_still=True)
def combo(t,d=66):
    i=1 if t<.48 else 2 if t<.95 else 3
    u=t-(0,.48,.95)[i-1]
    p=mix(i,d,u)
    w=hands('Punch'+str(i),u)
    if i>1 and u<.085:
        cut=.48 if i==2 else .47
        weight=ease(u/.085)
        p=blend(mix(i-1,d,cut),p,weight)
        last=hands('Punch'+str(i-1),cut)
        w=[a+(b-a)*weight for a,b in zip(last,w)]
    return pose(p,w)

if '--combo' in sys.argv:
    for j in range(56):
        combo(min(j/30,1.83))
        for v in ('side','near'):shot(1,66,v,f'combo{j}')
else:
    for d in nodes:
        for i in (1,2,3):
            t=A['Punch'+str(i)]['contact_s']
            show(i,d,t)
            for v in ('side','player','near'):shot(i,d,v,f'{i}_{d}')
