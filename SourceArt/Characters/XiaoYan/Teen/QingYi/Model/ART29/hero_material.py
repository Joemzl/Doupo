"""Build the editable, unbound Bake05 library. Source UVMap retained. Do not apply P1 or Jaw03 here."""
import bpy,numpy as np,sys,hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
src=root/'Assembly/UV05'
slots=dict(np.load(src/'Slots.npz'))
def material(sheet,ma,mip=0,mode='Lit'):
    ma.use_nodes=True
    nt=ma.node_tree
    nt.nodes.clear()
    make=nt.nodes.new
    link=nt.links.new
    dst=make('ShaderNodeOutputMaterial')
    dst.location=(640,40)
    uv=make('ShaderNodeUVMap')
    uv.uv_map='Atlas05'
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
    if mode in ('BaseColor','Normal','AO','ORM'):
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
    bump.uv_map='Atlas05'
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

def detail(ma,mode):
    ma.use_nodes=True
    nt=ma.node_tree
    nt.nodes.clear()
    link=nt.links.new
    dst=nt.nodes.new('ShaderNodeOutputMaterial')
    dst.location=(480,0)
    tex=nt.nodes.new('ShaderNodeVertexColor')
    tex.layer_name='UEPreview'
    tex.location=(-300,0)
    if mode=='Lit':
        bs=nt.nodes.new('ShaderNodeBsdfPrincipled')
        bs.inputs['Specular IOR Level'].default_value=.18
        bs.inputs['Roughness'].default_value=.68
        link(tex.outputs[0],bs.inputs[0])
    else:
        bs=nt.nodes.new('ShaderNodeEmission')
        if mode=='BaseColor':link(tex.outputs[0],bs.inputs[0])
        else:bs.inputs[0].default_value={'Normal':(.5,.5,1,1),'ORM':(1,.68,0,1),'AO':(1,1,1,1)}[mode]
    link(bs.outputs[0],dst.inputs[0])
def bind(mats,directory,level=0,mode='Lit'):
    global work
    work=directory/'Maps'
    for k,mat in zip(('Portrait','Arms'),mats):material(k,mat,level,mode)
    detail(mats[-1],mode)
def shader():
    return [bpy.data.materials.new('Slot_'+n) for n in ('Head','Cloth','Detail')]
def attribute(m,key,colors,kind):
    attr=m.color_attributes.get(key) or m.color_attributes.new(name=key,type=kind,domain='CORNER')
    assert attr.data_type==kind and attr.domain=='CORNER'
    mode='color_srgb' if kind=='BYTE_COLOR' else 'color'
    attr.data.foreach_set(mode,(colors.astype('f')/255).ravel())
    test=np.empty(colors.shape,'f')
    attr.data.foreach_get(mode,test.ravel())
    assert np.array_equal(np.rint(test*255),colors)
    return attr
def assign(o,mats,colors):
    m=o.data
    name=o.name
    m.materials.clear()
    for mat in mats:m.materials.append(mat)
    m.polygons.foreach_set('material_index',slots[name].astype('i'))
    m.uv_layers.active=m.uv_layers['Atlas05']
    m.uv_layers.active.active_render=True
    attribute(m,'UEPreview',colors,'FLOAT_COLOR')
    attribute(m,'FitColor',colors,'BYTE_COLOR')
    m.color_attributes.active_color=m.color_attributes['FitColor']
    m.update()
def library(folder):
    with bpy.data.libraries.load(str(src/'UV05.blend')) as (_,dst):
        dst.collections=['ART29_UV05']
    group=dst.collections[0]
    group.name='ART29_Bake05'
    bpy.context.scene.collection.children.link(group)
    mats=shader()
    bind(mats,folder)
    colors=dict(np.load(folder/'FitColor.npz'))
    for o in group.objects:assign(o,mats,colors[o.name])
    for im in bpy.data.images:
        if im.name.startswith(('Portrait_','Arms_')):
            im.pack()
            im.filepath_raw='//Maps/'+im.name
    bpy.data.libraries.write(str(folder/'Bake05.blend'),{group},fake_user=True,compress=True)
if __name__=='__main__':library(Path(sys.argv[-1]).resolve())
