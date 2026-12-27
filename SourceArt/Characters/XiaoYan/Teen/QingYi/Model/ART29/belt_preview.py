"""B03f release. Run from the private TA-10 directory created by stage4."""
import runpy,os,sys,json,bpy,hashlib,csv,math
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path.cwd().parents[3]/'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
assert Path.cwd()==root.parents[6]/'Saved/ART29/F4/TA-10',(root,root.parents[6])
for flag in ('PANTS','SIDEFIT','INNER','HEM05','LINER'):os.environ['TA10_'+flag]='1'
study=runpy.run_path(str(Path.cwd()/'Tools/TechArt/TA10/wear_p1.py'),run_name='trial')
assert study['revision']()=='f'
study['hem_release']()
obs=study['obj']
rig=obs['Armature']
meshes=[o for o in obs if o.type=='MESH']
print('GEOMETRY',len(meshes),len(rig.data.bones),sum(len(o.data.polygons) for o in meshes))
selected={n.image for label in ('QY_Head_H35','QY_Tunic') for n in obs[label].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('Color_')}
assert len(selected)==2
for im in list(bpy.data.images):
    if im.name.startswith('Color_') and im not in selected:im.name='Unused_'+im.name
"""Zone02 projection-free bake preview and editable packed library."""
from pathlib import Path
import bpy,runpy,sys,numpy as np,json
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path.cwd().parents[3]/'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
work=Path(sys.argv[-3]).resolve()
libb=runpy.run_path(str(root/'bake_source.py'))
part=runpy.run_path(str(root/'face_zone02.py'))
tool=runpy.run_path(str(root/'face_wear.py'))
geo=runpy.run_path(str(root/'belt_geo.py'))
libb['zones']=np.load(work.parent/'Zone03.npz')
code=(root/'face_proof.py').read_text(encoding='utf8').split('\nsetup()\n')[0]
code=code.replace("'QY_Tail','QY_Facing','QY_Belt'","'QY_Facing'")
__file__=str(root/"belt_preview.py")
exec(code.replace('Portrait.blend','LocalBake.blend').replace('ART29_FaceP1','ART29_Bake').replace("'FaceP1'","'Bake'"))
if 'QY_Tail_L' not in [o.name for o in meshes]:meshes.append(obs['QY_Tail_L'])
if 'QY_Belt' not in [o.name for o in meshes]:meshes.append(obs['QY_Belt'])
setup()
runpy.run_path(str(root/'body_seam.py'))['apply'](obs)
# Outside the two baked zones the hand materials share the preview shader. Fill their own corner bytes.
for ob in obs:
    if not ob.name.startswith(('Digit_','QY_Palm_')):continue
    m=ob.data
    attr=m.color_attributes.get('UEPreview') or m.color_attributes.new(name='UEPreview',type='FLOAT_COLOR',domain='CORNER')
    for p in m.polygons:
        col=m.materials[p.material_index].diffuse_color
        val=[min(1,max(0,12.92*t if t<.0031308 else 1.055*t**(1/2.4)-.055)) for t in col[:3]]
        for j in p.loop_indices:attr.data[j].color=(*val,1.)
rawpose=pose
def pose(i,tilt=None):
    rawpose(i,tilt)
    study['data']['drive']()
for ob in obs:
    if ob.name.startswith(('QY_Trouser_','QY_Boot','Digit_','QY_Palm_')):ob.hide_render=False
shifts=part['anchor']()
revise()
for ob in meshes:part['touch'](ob,shifts)
part['attach'](libb['zones'],obs)
for name in geo['belt']:
    geo['attach'](obs[name].data,name,libb['zones'])
    libb['table'][name]=dict(sheet='Arms')
shots=[('Down2',0,-38,16),('Half',5,0,None),('Front',0,0,None),('Up',0,0,-16),('UpR',0,-38,-16),('Eyes',6,38,None),('Arm',0,0,None)]
def group(tag,keep=None):
    for n,i,a,t in shots:
        if (keep is None or n in keep) and '--waist' not in sys.argv:
            render(n,tag,i,a,t,n=='Arm')
    if keep is None:
        for name,az in [('Belt',-16),('Rear',165)]:
            pose(0)
            aim=Vector((.051,-.023,.836))
            d=math.radians(az)
            cam.location=aim+Vector((math.sin(d)*1.55,-math.cos(d)*1.55,.20))
            cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
            cam.data.angle=math.radians(28)
            scene.render.filepath=str(out/(name+'_'+tag+'.png'))
            bpy.ops.render.render(write_still=True)
surface('Lit')
group('Source')
surface('Normal')
group('NormalBefore',['Down2','UpR'])
surface('Lit')
for n in ('QY_Ring','QY_Cord_L','QY_Cord_R'):
    m=obs[n].data
    m.materials[0]=m.materials[0].copy()
def masks():
    backup={}
    mats={}
    for o in meshes:
        m=o.data
        backup[o.name]=list(m.materials)
        rgb={'QY_Ring':(1,0,0),'QY_Cord_R':(0,1,0),'QY_Cord_L':(0,0,1)}.get(o.name,(0,0,0))
        if rgb not in mats:
            ma=bpy.data.materials.new('Mask')
            ma.use_nodes=True
            nt=ma.node_tree
            nt.nodes.clear()
            em=nt.nodes.new('ShaderNodeEmission')
            em.inputs[0].default_value=(*rgb,1)
            nt.links.new(em.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
            mats[rgb]=ma
        for i in range(len(m.materials)):m.materials[i]=mats[rgb]
    group('CordMask',['Front','UpR'])
    for n,links in backup.items():
        for i,orig in enumerate(links):obs[n].data.materials[i]=orig
masks()
mats={k:bpy.data.materials.new(k+'_Zone02') for k in ('Portrait','Arms')}
for name,meta in libb['table'].items():
    m=obs[name].data
    ix=libb['zones'][name+'_faces']
    if name in geo['belt']:geo['shape'](m,name)
    ni,nt,_,_=libb['tangent'](m,ix)
    if name=='QY_Head_H35':
        x,y,z=geo['coord'](m.vertices).T
        r=geo['ramp']
        jaw=r(34,17,abs(x))*r(1498,1478,z)*r(1450,1462,z)*r(-38,-65,y)
        w=jaw[geo['loops'](m),None]
        m.normals_split_custom_set(geo['unit'](ni*w+nt*(1-w)).tolist())
        m.update()
        m.calc_tangents(uvmap='Zone02')
        t=np.array([e.tangent[:] for e in m.loops]).reshape(-1,3,3)[ix]
        assert np.abs(np.linalg.norm(t,axis=2)-1).max()<.001
        m.free_tangents()
    m.materials.append(mats[meta['sheet']])
    slot=len(m.materials)-1
    for i in ix:m.polygons[int(i)].material_index=slot
    m.update()
def material(sheet,ma,mip=0,mode='Lit'):
    ma.use_nodes=True
    nt=ma.node_tree
    nt.nodes.clear()
    make=nt.nodes.new
    link=nt.links.new
    dst=make('ShaderNodeOutputMaterial')
    dst.location=(640,40)
    uv=make('ShaderNodeUVMap')
    uv.uv_map='Zone02'
    uv.location=(-1150,0)
    def image(key,row,space='Non-Color'):
        node=make('ShaderNodeTexImage')
        name=sheet+'_'+key+('_m'+str(mip) if mip else '')+'.png'
        im=bpy.data.images.get(name) or bpy.data.images.load(str(work/name))
        im.colorspace_settings.name=space
        node.image=im
        node.extension='EXTEND'
        node.location=(-900,row)
        link(uv.outputs[0],node.inputs[0])
        return node.outputs['Color']
    if mode in ('BaseColor','Normal','AO','Stress'):
        em=make('ShaderNodeEmission')
        link(image(mode,0,'sRGB' if mode=='BaseColor' else 'Non-Color'),em.inputs[0])
        link(em.outputs[0],dst.inputs[0])
        return
    base=image('BaseColor',320,'sRGB')
    normal=image('Normal',-350)
    orm=image('ORM',0)
    split=make('ShaderNodeSeparateColor')
    split.location=(-530,0)
    link(orm,split.inputs[0])
    bump=make('ShaderNodeNormalMap')
    bump.location=(-360,-320)
    bump.uv_map='Zone02'
    link(normal,bump.inputs['Color'])
    mix=make('ShaderNodeMixRGB')
    mix.location=(-285,320)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.4
    link(base,mix.inputs[1]);link(split.outputs[0],mix.inputs[2])
    bs=make('ShaderNodeBsdfPrincipled')
    bs.location=(90,50)
    bs.inputs['Specular IOR Level'].default_value=.18
    link(split.outputs[1],bs.inputs['Roughness'])
    link(split.outputs[2],bs.inputs['Metallic'])
    link(mix.outputs[0],bs.inputs['Base Color'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(bs.outputs[0],dst.inputs[0])
def bind(i=0,mode='Lit'):
    for n,ma in mats.items():material(n,ma,i,mode)
for mode in ('AO','Normal','BaseColor'):
    bind(0,mode)
    group(mode)
for level in (2,3,4):
    bind(level)
    group('Mip'+str(level))
bind()
group('Bake')
for im in bpy.data.images:
    if im.name.startswith(('Portrait_','Arms_')) and '_m' not in im.name:
        im.pack()
        im.filepath_raw='//'+im.name
pose(0)
if "--waist" not in sys.argv:export_study()
surface('Normal')
group('NormalAfter',['Down2','UpR'])
print('BAKE PREVIEW OK')
