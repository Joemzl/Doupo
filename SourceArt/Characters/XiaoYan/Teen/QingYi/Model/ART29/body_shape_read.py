import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
folder=Path(sys.argv[-1])
doc=json.loads((folder/'Parts.json').read_bytes())
with bpy.data.libraries.load(str(folder/'Body04.blend')) as (src,dst):
    assert not src.actions and not src.armatures and len(src.objects)==63
    dst.collections=['ART29_Body04']
objects=dst.collections[0].objects
assert set(doc['parts'])==set(objects.keys())
keys=set()
for o in objects:
    m=o.data
    a=doc['parts'][o.name]
    assert o.parent is None and not len(o.modifiers)
    data=np.array([v.co[:] for v in m.vertices],'f')
    assert hashlib.sha256(data.tobytes()).hexdigest()==a['point_sha256']
    assert hashlib.sha256(np.array([l.vertex_index for l in m.loops],'i').tobytes()).hexdigest()==a['loop_sha256']
    if m.shape_keys:
        assert not m.shape_keys.animation_data
        for k in m.shape_keys.key_blocks:
            assert not k.value and len(k.data)==len(data)
            if k.name!='Basis':keys.add(k.name)
            else:assert np.array_equal(data,np.array([v.co[:] for v in k.data],'f')),o.name
v=sum(len(o.data.vertices) for o in objects)
t=sum(len(o.data.loops)-2*len(o.data.polygons) for o in objects)
assert (v,t,len(keys))==(155148,300426,39)
print('READ OK',v,t,len(keys),len(objects),[(im.name,bool(im.packed_file)) for im in bpy.data.images if im.name.startswith('Color_')])
