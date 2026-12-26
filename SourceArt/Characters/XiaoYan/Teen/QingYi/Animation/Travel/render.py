"""Called by proof.py after sampling. Fixed-scale dolly shot, moving floor at 6 m/s."""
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
for j in range(-16,17):
 quad(0,j*.6,16,.007,0,(.40,.46,.49))
 quad(j*.6,0,.006,18,0,(.40,.46,.49))
 quad(0,j*.6,.34,.016,.001,(.80,.57,.25) if j % 3 == 0 else (.57,.64,.69))
 quad(j*.6,0,.016,.34,.001,(.80,.57,.25) if j % 3 == 0 else (.57,.64,.69))
geo=bpy.data.meshes.new('Test floor')
geo.from_pydata(points,[],faces)
geo.update()
attr=geo.color_attributes.new(name='Color',type='BYTE_COLOR',domain='POINT')
for color,v in zip(attr.data,colors):color.color=v
geo.color_attributes.active_color=attr
floor=bpy.data.objects.new('60cm grid',geo)
s.collection.objects.link(floor)
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2.24
for name in ('Left','Right','Back'):
 location=(-6,2.5,2.0) if name=='Back' else (-1.4,7,2.28)
 cam.location=location
 cam.rotation_euler=(V((0,0,.83))-cam.location).to_track_quat('-Z','Y').to_euler()
 for clip in ('Forward',name):
  for i in range(36):
   if '--key' in sys.argv and i not in (0,3,9,16,18,25,27,30):continue
   pose(clip,clip,0,i)
   floor.location=-dirs[name]*(.1*i)
   s.render.filepath=str(tmp/f'{name}_{clip}_{i:02}.png')
   bpy.ops.render.render(write_still=True)
