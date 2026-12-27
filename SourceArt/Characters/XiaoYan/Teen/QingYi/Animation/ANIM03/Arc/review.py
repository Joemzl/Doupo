import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from studio import cam,grid,group,copy,floorob
from mathutils import Euler
# Two simultaneous views. Right is a projection from the measured UE eye,
# left is a side reference. Shift to the right half with the sensor offset.
s.render.resolution_x,s.render.resolution_y=1376,448
s.cycles.samples=2
cam.data.type='PERSP'
cam.data.sensor_fit='HORIZONTAL'
# Horizontal gate for a 1024x576 reference, cropped uniformly to 688x448 per pane.
focal=512/math.tan(math.radians(34))
cam.data.angle=2*math.atan(688/focal)
cam.data.shift_x=-.25
def view(k,t,m):
    # UE X right, Y back, Z up. Actor's right = Blender -X.
    if k not in ('Jump','stationary'):
        j=min(295,max(276,round(275+t*60)))
        row=samples[j]
        eye=row['eye']-row['p']
        cam.location=Vec((-eye.x,eye.y,eye.z))*.01
        yaw=math.radians(-row['yaw']-90)
        pitch=math.radians(row['pitch'])
        fwd=Vec((math.sin(yaw)*math.cos(pitch),-math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    else:
        cam.location=Vec((-.85,5.628,3.103))
        fwd=Vec((0,-.970296,-.241922))
    # In-place camera relative to the feet. Keep the jump in world space.
    cam.data.shift_y=-.063 if k=='Jump' else -.083
    cam.location.z-=m.z
    cam.rotation_euler=fwd.to_track_quat('-Z','Y').to_euler()
    side=cam.rotation_euler.to_matrix()@Vec((-688/focal,-.12,-1))
    copy.location=cam.location+side*5.0
    copy.location.z=0
    copy.rotation_euler[2]=math.atan2((cam.location-copy.location).y,(cam.location-copy.location).x)
    floorob.location.z=-.051-m.z
    for col,i,a,obj in grid:
        obj.hide_render=bool(col)
        if a:
            obj.location=(i*.5,-m.y%2,-m.z)
            obj.scale.y=20
        else:
            obj.location=(0,i*.5-m.y%2,-m.z)
            obj.scale.x=20
def render(k,j,new):
    m=trial(k,j/60,new)
    view(k,j/60,m)
    s.render.filepath=str(tmp/f'{k}_{int(new)}_{j:03}.png')
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    if '--probe' in sys.argv:
        for k,j in [('DodgeBack',8),('Jump',16),('wall',10)]:render(k,j,True)
    else:
        for k,count in [('DodgeBack',30),('Jump',46),('wall',30),('hard',31),('stationary',28),('DodgePull',35)]:
            if '--jump' in sys.argv and k!='Jump':continue
            for j in range(count):
                for new in (False,True):render(k,j,new)
