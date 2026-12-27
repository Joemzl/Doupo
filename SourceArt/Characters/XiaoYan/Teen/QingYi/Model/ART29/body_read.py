import bpy,sys,numpy as np,json
from pathlib import Path
folder=Path(sys.argv[-1])
with bpy.data.libraries.load(str(folder/'Boot04.blend')) as (src,target):
    assert not src.armatures and not src.actions and len(src.objects)==4
    target.collections=['ART29_Boot04']
maps=np.load(folder/'BootMap.npz')
for name,stats in json.loads((folder/'Boot04.json').read_text())['boots'].items():
    o=target.collections[0].objects[name]
    assert len(o.data.polygons)==stats['after']
    assert o.data.uv_layers.active.name=='UVMap' and o.data.has_custom_normals
    assert all(len(v.groups)>0 for v in o.data.vertices)
    for k,n in [('vertex',len(o.data.vertices)),('face',len(o.data.polygons))]:
        assert np.array_equal(maps[name+'_old_to_'+k][maps[name+'_'+k+'_to_old']],np.arange(n))
    print(name,len(o.data.vertices),len(o.data.polygons))
