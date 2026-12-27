import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
from studio import cam,grid,group,copy,floorob,flat
s.render.resolution_x,s.render.resolution_y=1104,480
from mathutils import Euler
def target():
    geo=bpy.data.meshes.new('UE03')
    geo.from_pydata(ue3[1].tolist(),[],ue3[2])
    geo.update()
    o=bpy.data.objects.new('UE03',geo)
    group.objects.link(o)
    o.location.y=-.66
    colors=geo.color_attributes.new('Color','FLOAT_COLOR','POINT')
    colors.data.foreach_set('color',np.column_stack((ue3[3],np.ones(len(ue3[1])))).astype(np.float32).ravel())
    mat=flat(bpy.data.materials.new('UE03'))
    nodes=mat.node_tree.nodes
    vc=nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Color'
    for key in ['Diffuse BSDF','Emission']:mat.node_tree.links.new(vc.outputs[0],nodes[key].inputs[0])
    geo.materials.append(mat)
def camera(scale,theta,phi,tilt,z,offset=0):
    axis=Matrix.Rotation(math.radians(theta),3,'Z')
    cam.data.ortho_scale=scale
    copy.location=axis@Vec((scale*.5,0,0))
    copy.rotation_euler[2]=math.radians(theta-phi)
    center=axis@Vec((scale*.25,0,z))
    cam.location=center+axis@Vec((0,-8,tilt))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    for col,i,a,o in grid:o.hide_render=True
def frame(tag,i):
    s.render.filepath=str(tmp/f'{tag}{i:03}.png')
    bpy.ops.render.render(write_still=True)
def combo(t):
    i=1 if t<.48 else 2 if t<.95 else 3
    u=t-(0,.48,.95)[i-1]
    p=arc(i,66,u)
    if i>1 and u<.085:p=lerp(arc(i-1,66,.48 if i==2 else .47),p,ease(u/.085))
    apply(*p)
if __name__=='__main__':
    target()
    camera(4.48,87,-132,1.4,.90)
    for i in range(111):
        combo(min(i/60,1.83))
        frame('arc',i)
