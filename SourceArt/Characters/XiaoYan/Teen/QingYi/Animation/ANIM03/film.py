"""Blender Cycles CPU. Manual camera dolly for action comparison, no camera shake."""
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=3
s.cycles.max_bounces=0
s.cycles.use_denoising=False
s.render.use_persistent_data=True
s.render.resolution_x,s.render.resolution_y=704,486
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=12
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Slate')
s.world.color=(.053,.09,.14)
def material(name,rgb=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    mix=nodes.new('ShaderNodeAddShader')
    diff=nodes.new('ShaderNodeBsdfDiffuse')
    fill=nodes.new('ShaderNodeEmission')
    fill.inputs[1].default_value=.58
    link=mat.node_tree.links.new
    if rgb:
        for n in [diff,fill]:n.inputs[0].default_value=(*rgb,1)
    else:
        vc=nodes.new('ShaderNodeVertexColor')
        vc.layer_name='Color'
        for n in [diff,fill]:link(vc.outputs[0],n.inputs[0])
    link(diff.outputs[0],mix.inputs[0])
    link(fill.outputs[0],mix.inputs[1])
    link(mix.outputs[0],nodes.get('Material Output').inputs[0])
    return mat
mesh.data.materials[0]=material('v04')
def obj(pos,scale,mat):
    bpy.ops.mesh.primitive_cube_add(size=2,location=pos)
    o=bpy.context.object
    o.scale=scale
    o.data.materials.append(mat)
    return o
floor=obj((0,0,-.052),(30,30,.05),material('Slate',(.12,.178,.22)))
line=material('Ruler',(.24,.326,.365))
gold=material('Origin',(.76,.41,.086))
grid=[]
for j in range(-25,26):
    for side in [0,1]:
        p=(0,j*.5,0) if side else (j*.5,0,0)
        grid.append((Vec(p),obj(p,(18,.006,.001) if side else (.006,18,.001),gold if j in (-9,0,9) else line)))
wood=material('Post',(.226,.104,.051))
rope=material('Target',(.73,.471,.19))
markers=[obj((0,0,z),(.165,.165,h),mat) for z,h,mat in [(.8,.8,wood),(1.165,.14,rope)]]
markers[1].scale.x=markers[1].scale.y=.18
bpy.ops.object.light_add(type='SUN',location=(3,5,6))
bpy.context.object.rotation_euler=(.55,-.48,-2.7)
bpy.context.object.data.energy=2.5
bpy.context.object.data.angle=.018
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
jobs={'DodgeBack':24,'Dodge':24,'DodgeLeft':24,'DodgeRight':24,'RefDodge':24,
      'Jump':46,'AirPunch1':51,'AirPull':51,'AirBurst':61,'Sprint':43}
if '--studio' in sys.argv:jobs={}
for k,count in jobs.items():
    if '--only' in sys.argv and k not in sys.argv:continue
    for i in range(count):
        if '--quick' in sys.argv and i not in (0,2,8,15):continue
        t=i/60
        vs,m=play(k,t,.28 if k=='AirPunch1' else .10)
        if k=='AirPunch1':m.y=-.32*clamp((t-.28)/.22)
        if k=='AirBurst':m.y=-.5*clamp((t-.1)/.28)
        floor.location.z=-.052-m.z
        for pos,o in grid:o.location=pos-m
        for post in markers:
            post.location.y=-m.y-(5.5 if k in ('Dodge','Sprint') else 1.4 if k not in ('DodgeRight','DodgeLeft') else 2.3)
            post.location.x=-m.x
            post.location.z=(.8 if post==markers[0] else 1.165)-m.z
            if k=='AirPull':post.location.y=-5.5+3.3*clamp((t-.28)/.103125)
            if k=='AirBurst':post.location.y=-2.2-m.y
            post.hide_render=k in ('DodgeLeft','DodgeRight')
        high=k.startswith('Air') or k=='Jump'
        for view in ('side','player'):
            path=tmp/f'{k}_{view}_{i:03}.png'
            if '--fix' in sys.argv and not ((high and i<=33) or k=='Sprint'):continue
            if path.exists() and '--refresh' not in sys.argv:continue
            if view=='side':
                cam.data.type='ORTHO'
                cam.data.ortho_scale=4.38 if high else 3.19
                at=Vec((0,-.28,1.35 if high else .89))
                at.z-=m.z
                cam.location=at+Vec((-8,1.12,1.22))
            else:
                cam.data.type='PERSP'
                cam.data.angle=math.radians(68)
                at=Vec((-.51,-.42,1.2 if high else .84))
                cam.location=Vec((-1.46,3.88,2.03)) if high else Vec((-1.32,2.70,1.64))
            cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
            if view=="player":cam.location.z-=m.z
            s.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
