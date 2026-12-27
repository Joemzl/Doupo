import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hemcheck import *
from studio import cam,copy,grid
for col,i,axis,o in grid:o.hide_render=True
s.render.resolution_x,s.render.resolution_y=980,340
cam.data.ortho_scale=2.00
axis=Matrix.Rotation(math.radians(35),3,'Z')
copy.location=axis@Vec((1.0,0,0))
copy.rotation_euler[2]=math.radians(-84)
center=axis@Vec((.5,0,.995))
cam.location=center+axis@Vec((0,-8,.7))
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
s.cycles.samples=4

for j in (78,90):
    for ver in (0,16,18):
        solve(j/120,ver)
        s.render.filepath=str(folder/f'joint{j}_{ver}.png')
        bpy.ops.render.render(write_still=True)
