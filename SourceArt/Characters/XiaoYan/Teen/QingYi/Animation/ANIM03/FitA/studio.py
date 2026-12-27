"""Two object instances of the same solved FitA pose, same clock. CPU only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import *
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=2
s.cycles.max_bounces=0
s.cycles.use_denoising=False
s.render.use_persistent_data=True
s.render.resolution_x,s.render.resolution_y=1200,504
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=12
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Cool')
s.world.color=(.25,.3,.36)
def flat(mat,col=None):
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    color=bs.inputs[0] if bs else None
    rgb=col if col else color.default_value[:3] if color else mat.diffuse_color[:3]
    link=mat.node_tree.links.new
    mix=nodes.new('ShaderNodeAddShader')
    diff=nodes.new('ShaderNodeBsdfDiffuse')
    fill=nodes.new('ShaderNodeEmission')
    fill.inputs[1].default_value=.64
    for n in (diff,fill):
        if color and color.is_linked:link(color.links[0].from_socket,n.inputs[0])
        else:n.inputs[0].default_value=(*rgb,1)
    link(diff.outputs[0],mix.inputs[0])
    link(fill.outputs[0],mix.inputs[1])
    link(mix.outputs[0],nodes.get('Material Output').inputs[0])
    return mat
for mat in list(bpy.data.materials):flat(mat)
# Preserve the source objects and their rig. Display one rotated instance to the right.
group=bpy.data.collections.new('FitA studio')
s.collection.children.link(group)
for obj in [rig,*obs.values()]:
    for c in list(obj.users_collection):c.objects.unlink(obj)
    group.objects.link(obj)
def box(name,pos,scale,mat):
    bpy.ops.mesh.primitive_cube_add(size=2,location=pos)
    o=bpy.context.object
    o.name=name
    o.scale=scale
    o.data.materials.append(mat)

    return o
floor=flat(bpy.data.materials.new('Floor'),(.105,.153,.176))
gridmat=flat(bpy.data.materials.new('grid'),(.27,.38,.41))
gold=flat(bpy.data.materials.new('line'),(.8,.49,.18))
grid=[]
# One shared floor and grid below both views. Pixel halves rendered in separate slots via crop.
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.051))
floorob=bpy.context.object
floorob.scale=(60,60,.05)
floorob.data.materials.append(floor)
for col in (0,1):
    for i in range(-12,13):
        for axis in (0,1):
            o=box('grid',Vec(),(.004,6,.0002) if axis else (1,.005,.0002),gold if i%4==0 else gridmat)
            grid.append((col,i,axis,o))
bpy.ops.object.light_add(type='SUN',location=(3,5,6))
light=bpy.context.object
light.rotation_euler=(.55,-.48,-2.7)
light.data.energy=2.3
light.data.use_shadow=False
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=5.16
cam.rotation_euler=(Vec((0,1,-.21))).to_track_quat('-Z','Y').to_euler()
# Original faces -Y. Looking from -Y gives the front angle. Duplicate is rear three-quarter.
copy=bpy.data.objects.new('angle',None)
copy.instance_type='COLLECTION'
copy.instance_collection=group
s.collection.objects.link(copy)
def render(k,t,label):
    m=play(k,t)
    high=k=='Jump' or k in air
    scale=7.12 if high else 5.16
    cam.data.ortho_scale=scale
    center=Vec((scale*.25,0,1.39 if high else .936))
    cam.location=center+Vec((0,-8,1.68))
    floorob.location.z=-.051
    # In-place character. Move grid by the negative program projection for each view.
    cam.location.z-=m.z
    floorob.location.z-=m.z
    copy.location=Vec((scale*.5,0,0))
    copy.rotation_euler[2]=math.radians(112 if k not in ('RunLeft','DodgeLeft') else -112)
    for col,i,axis,o in grid:
        x=scale*.5*col
        shift=copy.rotation_euler.to_matrix()@m if col else m
        if axis:
            dx=i*.5-shift.x%2
            o.location=Vec((x+dx if abs(dx)<scale*.25 else -100,0,-m.z))
        else:
            o.scale.x=scale*.25-.01
            o.location=Vec((x,i*.5-shift.y%2,-m.z))
    s.render.filepath=str(tmp/(label+'.png'))
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    if '--probe' in sys.argv:
        for k,t in [('Punch1',.22),('DodgeBack',.13),('Jump',.27)]:render(k,t,k)
    else:
        for k,d in clips.items():
            for i in range(math.ceil(d*24)):
                tag=f'{k}_{i:03}'
                if not (tmp/(tag+'.png')).exists():render(k,i/24,tag)
