"""Apply only to a private duplicate of the three Hem02 materials. No file writes on import."""
import bpy
import numpy as np


def sync_materials():
    # Unshared clones. Only the 3 extra pieces are allowed to receive them.
    expected={'QY_Lining_L':[(.024,.051,.063)],
              'QY_Facing_L':[(.035,.082,.098),(.79,.81,.87)],
              'QY_FacingRear_L':[(.035,.082,.098),(.79,.81,.87)]}
    changes=[]
    for name,colors in expected.items():
        ob=bpy.data.objects[name]
        assert len(ob.data.materials)==len(colors) and ob.data.users==1
        for slot,rgb in zip(ob.material_slots,colors):
            src=slot.material
            assert np.allclose(src.diffuse_color[:3],rgb,atol=1e-6)
            bs=next(n for n in src.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            assert not bs.inputs['Base Color'].is_linked
            current=bs.inputs['Base Color'].default_value[:3]
            if np.allclose(current,rgb):continue
            assert np.allclose(current,[.8,.8,.8]),(name,current)
            changes.append((slot,src,bs.name))
    for slot,src,name in changes:
        mat=src.copy()
        mat.node_tree.nodes[name].inputs['Base Color'].default_value=src.diffuse_color
        slot.material=mat
    return len(changes)


if __name__=='__main__':
    import runpy,sys
    from pathlib import Path
    ctx=runpy.run_path(str(Path(__file__).with_name('surface_views.py')))
    ctx['studio']()
    views=ctx['cameras'](False)
    sc=ctx['sc']
    folder=Path(sys.argv[-1]).resolve()
    folder.mkdir(exist_ok=False)
    assert sync_materials()==5
    assert sync_materials()==0
    for label in ('Tail','Waist','BeltFront'):
        ctx['aim'](*views[label])
        sc.render.filepath=str(folder/(label+'_Synced.png'))
        bpy.ops.render.render(write_still=True)
