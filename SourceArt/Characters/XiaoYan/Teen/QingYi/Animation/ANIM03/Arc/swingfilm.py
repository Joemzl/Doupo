import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from swingtest import *
from studio import cam,copy,grid
for col,i,axis,o in grid:o.hide_render=True
s.render.resolution_x,s.render.resolution_y=1088,472
cam.data.ortho_scale=3.42
axis=Matrix.Rotation(math.radians(28),3,'Z')
copy.location=axis@Vec((1.71,0,0))
copy.rotation_euler[2]=math.radians(-104)
center=axis@Vec((.855,0,1.034))
cam.location=center+axis@Vec((0,-8,.7))
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
for j in range(79):
    for ver in (0,1):
        put(read(j/60,ver),j/60)
        s.render.filepath=str(folder/f'arm{ver}_{j:03}.png')
        bpy.ops.render.render(write_still=True)
