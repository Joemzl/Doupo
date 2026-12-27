"""Factory append and dry-run export. Reuse the exact UV05 shape and frame assertions."""
import sys,runpy,json,numpy as np,bpy,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
release=Path(sys.argv[-2]).resolve()
sys.argv[-2]=str(root/'Assembly/UV05')
code=(root/'body05_check.py').read_text(encoding='utf8').split("scene.render.engine=")[0]
exec(code.replace("folder/'UV05.blend'","release/'Bake05.blend'"))
slots=dict(np.load(folder/'Slots.npz'))
colors=dict(np.load(release/'FitColor.npz'))
mats=['Slot_Head','Slot_Cloth','Slot_Detail']
images=set()
for n,o in obs.items():
    m=o.data
    assert list(m.materials.keys())==mats
    assert np.array_equal(extract(m.polygons,'material_index',1,'i')[:,0],slots[n])
    for attr,mode in [('FitColor','color_srgb'),('UEPreview','color')]:
        arr=extract(m.color_attributes[attr].data,mode,4)
        assert np.array_equal(np.rint(arr*255),colors[n]),n
    for ma in m.materials:
        for node in ma.node_tree.nodes:
            if node.type=='TEX_IMAGE':
                image=node.image
                assert image.packed_file.data==(release/'Maps'/image.name).read_bytes()
                images.add(image.name)
assert len(images)==6
meta=dict(keys=sorted(keys),mats=mats,triangles=sum(count.values()),images=sorted(images),
          max_frame_error=float(max(v[0] for v in report.values())),
          max_normal_error=float(max(v[1] for v in report.values())),corners=sum(v[2] for v in report.values()))
(out/'load.json').write_text(json.dumps(meta,indent=1)+'\n')
print('OK',meta['max_frame_error'],meta['corners'])
