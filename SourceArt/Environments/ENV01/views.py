import bpy as b, math, json
from pathlib import Path
from mathutils import Vector
src=Path(__file__).resolve().parent
out=src.parents[2]/'Handoff'/'ENV01'
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
s=b.context.scene
b.ops.import_scene.gltf(filepath=str(src/'HillCourt.glb'))
meshes=[o for o in s.objects if o.type=='MESH']
assert len(meshes)==5
for o in list(s.objects):
    if o.type=='LIGHT': b.data.objects.remove(o,do_unlink=True)
rows=[]
for o in meshes:
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    rows.append(dict(name=o.parent.parent.name,tri=len(o.data.polygons),bounds=[list(map(f,zip(*pts))) for f in [min,max]],xy=[[p.x,p.y] for p in pts]))
    m=o.active_material
    col={'Clay':(.48,.33,.19),'Timber':(.26,.085,.022),'Slate':(.11,.16,.19)}[m.name]
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*col,1)
s.world=b.data.worlds.new('Sky')
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.58,.73,.85,1)
b.ops.object.light_add(type='SUN',rotation=(.55,-.6,-.3))
sun=b.context.object.data
sun.energy=3.5
sun.angle=.12
sun.color=(1,.88,.71)
s.render.engine='CYCLES'
s.cycles.samples=8
s.cycles.use_denoising=True
s.render.resolution_x=1440
s.render.resolution_y=810
s.render.resolution_percentage=100
post=next(o for o in meshes if o.parent.parent.name=='TrainingPost')
base=post.matrix_world.copy()
b.ops.mesh.primitive_uv_sphere_add(radius=.4,location=(0,-3.5,.9))
proxy=b.context.object
proxy.name='P_40x90_clearance_only'
for v in proxy.data.vertices:
    v.co.z+=.5 if v.co.z>0 else -.5
mat=b.data.materials.new('Clearance')
mat.diffuse_color=(.03,.21,.24,1)
proxy.data.materials.append(mat)
pitch=math.radians(14)
eye=[.45,-3.5-4.8*math.cos(pitch),1.7+4.8*math.sin(pitch)]
views={'A':(eye,[.45,-3.5,1.7],68),'B':(eye,[.45,-3.5,1.7],68),'C':([2.9,1.7,1.68],[.5,5.9,1.27],78),'D':([7.6,-.75,2.45],[0,-.75,.8],64)}
for name,(eye,aim,fov) in views.items():
    post.matrix_world=base
    post.matrix_world.translation=Vector((0,-1.3 if name=='B' else 2,.8))
    if name=='A': print('POST',base.translation,post.matrix_world.translation)
    b.ops.object.camera_add(location=eye)
    c=b.context.object
    c.name=name
    c.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    c.data.clip_start=.08
    c.data.angle=math.radians(fov)
    s.camera=c
    s.render.filepath=str(out/(name+'.png'))
    b.ops.render.render(write_still=True)
(out/'scene.json').write_text(json.dumps(dict(views=views,meshes=rows),indent=1))
s.render.filepath='//preview.png'
s.camera=s.objects['A']
b.ops.wm.save_as_mainfile(filepath=str(src/'Review.blend'))
