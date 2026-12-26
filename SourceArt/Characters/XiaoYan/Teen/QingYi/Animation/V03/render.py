"""Called by proof.py after sampling. Fixed-scale dolly shot, moving floor at 4.5m / 0.28s."""
s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=540
s.render.resolution_y=540
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.display.render_aa='16'
sh=s.display.shading
sh.color_type='VERTEX'
sh.show_specular_highlight=False
sh.show_cavity=True
sh.cavity_type='WORLD'
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Review')
s.world.color=(.32,.39,.45)
points=[]
faces=[]
colors=[]
def quad(x,y,w,d,z,col):
 k=len(points)
 points.extend([(x-w,y-d,z),(x+w,y-d,z),(x+w,y+d,z),(x-w,y+d,z)])
 faces.append(tuple(range(k,k+4)))
 colors.extend([(*col,1)]*4)
quad(0,0,16,18,-.002,(.237,.306,.367))
for j in range(-12,13):
 quad(0,j*.5,16,.007,0,(.40,.46,.49))
 quad(j*.5,0,.006,18,0,(.40,.46,.49))
 quad(0,j*.5,.34,.016,.001,(.80,.57,.25) if j in (0,9) else (.57,.64,.69))
geo=bpy.data.meshes.new('Test floor')
geo.from_pydata(points,[],faces)
geo.update()
attr=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
for color,v in zip(attr.data,colors):color.color=v
geo.color_attributes.active_color=attr
floor=bpy.data.objects.new('50cm grid',geo)
s.collection.objects.link(floor)
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2.12
for view,location in [('side',(-7,1.95,2.35)),('rear',(-2.5,7,2.15))]:
 cam.location=location
 cam.rotation_euler=(V((0,-.03,.875))-cam.location).to_track_quat('-Z','Y').to_euler()
 for version,frames in clips.items():
  for i in range(18):
   t=min(i/60,.28)
   set_pose(frames,t)
   floor.location.y=-4.5*t/.28
   s.render.filepath=str(tmp/f'{view}_{version}_{i:02}.png')
   bpy.ops.render.render(write_still=True)
