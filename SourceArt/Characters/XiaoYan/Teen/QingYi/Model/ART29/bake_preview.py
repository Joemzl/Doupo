"""Zone02 projection-free bake preview and editable packed library."""
from pathlib import Path
import bpy,runpy,sys,numpy as np,json
root=Path(__file__).resolve().parent
work=Path(sys.argv[-3]).resolve()
libb=runpy.run_path(str(root/'bake_source.py'))
part=runpy.run_path(str(root/'face_zone02.py'))
tool=runpy.run_path(str(root/'face_wear.py'))
code=(root/'face_proof.py').read_text(encoding='utf8').split('\nsetup()\n')[0]
exec(code.replace('Portrait.blend','LocalBake.blend').replace('ART29_FaceP1','ART29_Bake').replace("'FaceP1'","'Bake'"))
setup()
shifts=part['anchor']()
revise()
for ob in meshes:part['touch'](ob,shifts)
part['attach'](libb['zones'],obs)
shots=[('Front',0,0,None),('Up',0,0,-16),('UpR',0,-38,-16),('Eyes',6,38,None),('Arm',0,0,None)]
def group(tag,keep=None):
    for n,i,a,t in shots:
        if keep is None or n in keep:
            render(n,tag,i,a,t,n=='Arm')
surface('Lit')
group('Source')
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
    libb['tangent'](m,ix)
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
    group(mode,['Front','Arm','UpR'])
for level in (2,3,4):
    bind(level)
    group('Mip'+str(level),['Front','Arm'])
bind()
group('Bake')
for im in bpy.data.images:
    if im.name.startswith(('Portrait_','Arms_')) and '_m' not in im.name:
        im.pack()
        im.filepath_raw='//'+im.name
pose(0)
export_study()
print('BAKE PREVIEW OK')
