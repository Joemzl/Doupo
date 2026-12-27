"""Independently append UV05, compare each shape key against Body04, test UV0 and all frame streams."""
import bpy,json,numpy as np,sys,hashlib,math
from pathlib import Path
from mathutils import Vector
from collections import Counter
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
folder,out=map(Path,sys.argv[-2:])
folder=folder.resolve()
out=out.resolve()
out.mkdir(exist_ok=False)
layout=np.load(folder/'Layout.npz')
streams=np.load(folder/'Frames.npz')
groups=json.loads((folder/'density.json').read_bytes())['parts']
def extract(group,key,k,dtype='f'):
    a=np.empty((len(group),k),dtype)
    group.foreach_get(key,a.ravel())
    return a
def read(path,collection):
    with bpy.data.libraries.load(str(path)) as (src,dst):
        assert len(src.objects)==63 and not src.armatures and not src.actions
        names=src.objects[:]
        dst.objects=names[:]
    return dict(zip(names,dst.objects))
obs=read(folder/'UV05.blend','ART29_UV05')
before=read(root/'Assembly/Body04/Body04.blend','ART29_Body04')
assert set(obs)==set(before)==set(groups)
count=Counter();keys=set()
report={}
scene=bpy.context.scene
for o in list(scene.objects):o.hide_render=True
for n,o in obs.items():
    m=o.data;b=before[n].data
    scene.collection.objects.link(o)
    assert m.uv_layers.active.name=='Atlas05'
    assert np.array_equal(extract(m.vertices,'co',3),extract(b.vertices,'co',3))
    assert np.array_equal(extract(m.loops,'vertex_index',1,'i'),extract(b.loops,'vertex_index',1,'i'))
    if b.shape_keys:
        assert m.shape_keys and list(m.shape_keys.key_blocks.keys())==list(b.shape_keys.key_blocks.keys())
        for k in b.shape_keys.key_blocks:
            u=m.shape_keys.key_blocks[k.name]
            assert np.array_equal(extract(u.data,'co',3),extract(k.data,'co',3)) and u.value==0
            if k.name!='Basis':keys.add(k.name)
    if b.uv_layers.active:
        assert np.array_equal(extract(m.uv_layers[b.uv_layers.active.name].data,'uv',2),extract(b.uv_layers.active.data,'uv',2))
    if n=='QY_Head_H35':assert m.get('TA10_Jaw03')=='v1'
    a=layout[n]
    assert np.array_equal(extract(m.uv_layers['Atlas05'].data,'uv',2)*2048,a)
    count[groups[n]['sheet']]+=len(layout[n+'_faces'])
    # Simulate UV0 transfer on a disposable copy, preserving Blender custom normal encoding.
    for layer in list(m.uv_layers):
        if layer.name!='Atlas05':m.uv_layers.remove(layer)
    m.uv_layers['Atlas05'].name='UVMap'
    m.uv_layers.active_index=0
    m.uv_layers[0].active_render=True
    m.update()
    m.calc_tangents(uvmap='UVMap')
    t=extract(m.loops,'tangent',3);bsg=extract(m.loops,'bitangent_sign',1)
    norm=extract(m.corner_normals,'vector',3)
    err=np.max(np.linalg.norm(t-streams[n+'_tangent'][:,:3],axis=1))
    normerr=np.max(np.linalg.norm(norm-streams[n+'_normal'],axis=1))
    assert not np.any(abs(np.linalg.norm(t,axis=1)-1)>.001) and err<.001 and normerr<.001,n
    assert np.array_equal(bsg[:,0],streams[n+'_tangent'][:,3]),n
    report[n]=[float(err),float(normerr),len(t)]
    m.free_tangents()
assert len(keys)==39 and sum(count.values())==300426
(out/'readback.json').write_text(json.dumps(report,indent=1)+'\n')
print(count,len(keys),np.max(list(report.values()),axis=0),sum(r[2] for r in report.values()),flush=True)
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=3
scene.cycles.use_denoising=True
scene.cycles.max_bounces=1
scene.render.resolution_x=scene.render.resolution_y=920
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('Neutral')
scene.world.color=(.31,.31,.31)
for xyz,power in [((-.9,-1.5,1.8),36),((1.15,-.65,1.75),16),((.6,1.3,1.8),36)]:
    lamp=bpy.data.lights.new('Soft','AREA')
    lamp.energy=power;lamp.size=1.
    light=bpy.data.objects.new('Soft',lamp);scene.collection.objects.link(light)
    light.location=xyz;light.rotation_euler=(Vector((0,0,1.))-light.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Grid',bpy.data.cameras.new('Grid'))
scene.collection.objects.link(cam);scene.camera=cam
cam.data.type='ORTHO'
def render(label,angle,z,span,x=0,y=0):
    a=math.radians(angle)
    aim=Vector((x,y,z))
    cam.location=aim+Vector((2*math.sin(a),-2*math.cos(a),.12))
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    scene.render.filepath=str(out/(label+'.png'))
    bpy.ops.render.render(write_still=True)
mats={}
for name,a,b in [('Portrait',(.085,.135,.155),(.64,.78,.81)),('Arms',(.015,.082,.095),(.58,.79,.81))]:
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    check=tree.nodes.new('ShaderNodeTexChecker')
    check.inputs[1].default_value=(*a,1)
    check.inputs[2].default_value=(*b,1)
    check.inputs['Scale'].default_value=128
    tree.links.new(tree.nodes.new('ShaderNodeUVMap').outputs[0],check.inputs[0])
    bs=tree.nodes.get('Principled BSDF')
    tree.links.new(check.outputs[0],bs.inputs[0])
    bs.inputs['Roughness'].default_value=.84
    mats[name]=mat
for name,o in obs.items():
    o.data.materials.clear()
    o.data.materials.append(mats[groups[name]['sheet']])
render('Front',0,.86,1.84)
render('Back',180,.86,1.84)
render('Portrait',-38,1.491,.48)
render('Cuff',-17,1.104,.54,-.276)
render('RightSlit',-131,.876,.51,-.105)
render('Waist',16,.833,.72)
render('Feet',-25,.153,.52)
