"""ART-22. Standalone visual input proxy, in mm. Run from factory-startup."""
from pathlib import Path
from math import cos, sin, tau
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
out = root / 'Views'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.001
sc.render.engine = 'CYCLES'
sc.cycles.samples = 6
sc.cycles.max_bounces = 3
sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = 1024
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'AgX'
sc.world = bpy.data.worlds.new('Neutral studio')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.65, .66, .69, 1)

# Closed lathed section, 18 mm bore, 26 mm outside, 7.2 mm deep.
# Narrow oxidised grooves set into the polished black surface.
front = [(9,0),(9,-2.66),(9.06,-2.97),(9.25,-3.25),(9.47,-3.43),
         (9.78,-3.54),(10.2,-3.59),(10.65,-3.6),(10.74,-3.57),
         (10.8,-3.47),(10.89,-3.47),(10.95,-3.57),(11.05,-3.59),
         (11.73,-3.53),(12.09,-3.44),(12.39,-3.3),(12.67,-3.05),
         (12.83,-2.79),(12.9,-2.52),(12.93,-2.26),(12.9,-2.16),
         (12.78,-2.08),(12.78,-1.93),(12.91,-1.84),(12.96,-1.74),
         (13,0)]
profile = front + [(r,-y) for r,y in front[-2:0:-1]]
verts, faces, slots = [], [], []
n, k = 192, len(profile)
for i in range(n):
    a = tau*i/n
    for j,(r,y) in enumerate(profile):
        verts.append((r*cos(a),y,r*sin(a)))
        p, q = i*k, (i+1)%n*k
        t = (j+1)%k
        faces.append((p+j, p+t, q+t, q+j))
        slots.append(1 if min(j,k-1-j) in (8,9,10,20,21,22) else 0)
me = bpy.data.meshes.new('Ring')
me.from_pydata(verts, [], faces)
me.update()
obj = bpy.data.objects.new('XiaoYan_Teen_QingYi_Ring_Reference', me)
sc.collection.objects.link(obj)
for name, colour, metal, rough in [('Black jade',(.022,.015,.022,1),.35,.32),
                                    ('Oxide',(.048,.027,.019,1),.58,.44)]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = colour
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    me.materials.append(mat)
for poly, slot in zip(me.polygons,slots):
    poly.material_index = slot
    poly.use_smooth = True
if me.polygons[0].normal.x > 0:
    me.flip_normals()

def place(data, pos):
    o = bpy.data.objects.new(data.name, data)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return o

for label,pos,power,size,col in [
    ('Key',(-21,-24,36),14000,27,(1,.91,.83)),
    ('Edge',(20,22,20),15000,18,(.76,.87,1)),
    ('Strip',(24,-18,-17),6000,15,(.88,.9,1)),
    ('Fill',(-22,15,-13),4400,24,(1,.88,.78))]:
    light = bpy.data.lights.new(label, 'AREA')
    light.energy, light.size, light.color = power,size,col
    place(light,pos)
cam = bpy.data.cameras.new('Ortho')
cam.type, cam.ortho_scale = 'ORTHO', 32
sc.camera=place(cam,(0,-70,0))
for name,pos in [('main',(0,-70,0)),('back',(0,70,0)),('left',(-70,0,0)),('right',(70,0,0))]:
    sc.camera.location = pos
    sc.camera.rotation_euler = (-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = str(out / (name+'_view.png'))
    bpy.ops.render.render(write_still=True)
