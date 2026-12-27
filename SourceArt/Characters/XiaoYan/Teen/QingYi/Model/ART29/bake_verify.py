import bpy,sys,numpy as np,json
from pathlib import Path
p=Path(sys.argv[-1])
with bpy.data.libraries.load(str(p/'LocalBake.blend')) as (src,dst):
    print('IN',src.scenes,src.actions,src.armatures,len(src.objects))
    assert not src.armatures and not src.actions
    dst.collections=['ART29_Bake']
obs=dst.collections[0].objects
for name in ['LidUpper_L','LidUpper_R','LidLower_R','LidLower_L']:
    assert 'Blink' in obs[name].data.shape_keys.key_blocks
for side in 'LR':
    assert len(obs['Iris_'+side].data.shape_keys.key_blocks)==9
assert len([i for i in bpy.data.images if i.name.startswith('Color_') and i.packed_file])==2
assert len([i for i in bpy.data.images if i.name.startswith(('Arms_','Portrait_')) and i.packed_file])==6
pack=np.load(Path(sys.argv[-2])/'Zone02.npz')
for n,stats in json.loads((Path(sys.argv[-2]).parent/'FaceP1/Zones.json').read_bytes()).items():
    m=obs[n].data
    assert m.uv_layers.active.name=='UVMap'
    a=np.array([l.uv[:] for l in m.uv_layers['Zone02'].data]).reshape(-1,3,2)*2048
    assert np.array_equal(pack[n],a[pack[n+'_faces']])
    slot=m.materials.find(stats['sheet']+'_Zone02')
    assert slot>=0
    assert np.array_equal(np.flatnonzero([f.material_index==slot for f in m.polygons]),pack[n+'_faces'])

    m.calc_tangents(uvmap='Zone02')
    tangent=np.empty((len(m.loops),3),'f')
    m.loops.foreach_get('tangent',tangent.ravel())
    length=np.linalg.norm(tangent.reshape(-1,3,3)[pack[n+'_faces']],axis=2)
    assert np.max(abs(length-1))<.001,n
    m.free_tangents()

if (p/'Maps').is_dir():
    for im in bpy.data.images:
        if im.name.startswith(('Arms_','Portrait_')):
            assert bytes(im.packed_file.data)==(p/'Maps'/im.name).read_bytes(),im.name
            assert im.colorspace_settings.name==('sRGB' if 'BaseColor' in im.name else 'Non-Color')
    print('PACKED MAPS OK')
print('LIB OK',len(obs))
