import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from post03 import ue3
s.render.resolution_x,s.render.resolution_y=768,512
s.cycles.samples=5
copy.hide_render=True
for col,i,a,o in grid:o.hide_render=True
floorob.hide_render=True
geo=bpy.data.meshes.new('UE03')
geo.from_pydata(ue3[1].tolist(),[],ue3[2])
geo.update()
post=bpy.data.objects.new('UE03',geo)
s.collection.objects.link(post)
colors=geo.color_attributes.new('Color','FLOAT_COLOR','POINT')
colors.data.foreach_set('color',np.column_stack((ue3[3],np.ones(len(ue3[1])))).astype(np.float32).ravel())
mat=flat(bpy.data.materials.new('UE03'))
nodes=mat.node_tree.nodes
vc=nodes.new('ShaderNodeVertexColor')
vc.layer_name='Color'
for key in ['Diffuse BSDF','Emission']:mat.node_tree.links.new(vc.outputs[0],nodes[key].inputs[0])
geo.materials.append(mat)
def picture(label,pos,angle,span):
    cam.data.ortho_scale=span
    cam.location=Vec(pos)+Vec(angle).normalized()*5
    cam.rotation_euler=(Vec(pos)-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(tmp/(label+'.png'))
    bpy.ops.render.render(write_still=True)
post.hide_render=True
issues=[
('DodgeRight',.13,'neck',(1,-1,.22),.64),
('DodgeBack',.40,'neck',(-1,-1,.15),.62),
('Run',.60,'pelvis',(1,-.45,.05),1.14),
('RunBack',.2,'upperarm_r',(-1,.55,.2),.82),
('DodgePull',.166,'pelvis',(.35,-1,-.14),1.20),
('Dodge',.2375,'foot_l',(1,-.3,.12),.73),
('Punch1',.22,'hand_l',(1,-.8,.2),.34),
('Punch2',.2,'hand_r',(-1,-.65,.25),.34),
('Pull',.18,'hand_r',(-1,-.6,.1),.48),
('Jump',.575,'foot_r',(-1,-.3,.05),.78),
('BlockPull',.166,'pelvis',(-1,.7,.15),1.86),
('DodgeBack',.05416667,'foot_l',(1,0,.04),.84)]
for j,(k,t,b,angle,span) in enumerate(issues):
    play(k,t)
    target=P[b].head.copy()
    if b.startswith('hand'):target=target.lerp(P[b].tail,.76)
    if b=='pelvis':target.z-=.1
    if b.startswith('foot'):target.y-=.05
    if b.startswith('foot'):
        floorob.hide_render=False
        floorob.location.z=-.051
    else:floorob.hide_render=True
    picture(f'issue{j}',target,angle,span)
post.hide_render=False
floorob.hide_render=True
for i in (1,2,3):
    for j,d in enumerate((108,66,108,112)):
        k='Punch'+str(i)
        if j==0:play(k,meta[k]['contact_s'])
        else:apply(*close(i,d,meta[k]['contact_s']))
        post.location.y=-d/100
        picture(f'post{i}_{j}',(0,-d/100+.31,1.12),(-1 if i==2 else 1,.06,.05),.86)
