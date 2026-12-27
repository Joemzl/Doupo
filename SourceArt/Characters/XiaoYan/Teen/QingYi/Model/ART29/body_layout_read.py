"""Read only the released Body04 Basis. Derive UV faces for the 63 original pieces."""
from pathlib import Path
import sys,bpy,numpy as np,json,hashlib
root=Path(__file__).resolve().parent
src=root/'Assembly/Body04/Body04.blend'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='17e1a36fb5314c9fff77035bc5afd2b71ecdde19e16d0af4663a37db2016efbf'
out=Path(sys.argv[-1])
out.mkdir(exist_ok=False)
with bpy.data.libraries.load(str(src)) as (_,dst):dst.collections=['ART29_Body04']
group=dst.collections[0]
bpy.context.scene.collection.children.link(group)
meta={}
pack={}
z=np.load(root/'Assembly/Zone02/Zone02.npz')
edges=np.load(root/'Assembly/PreflightB/corners.npz')
for o in list(group.objects):
    n=o.name;m=o.data
    m.calc_loop_triangles()
    ix=np.array([t.polygon_index for t in m.loop_triangles],'i')
    loops=np.array([t.loops[:] for t in m.loop_triangles],'i')
    v=np.array([p.co[:] for p in m.vertices])*1000
    f=np.array([t.vertices[:] for t in m.loop_triangles],'i')
    a,b,c=v[f].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    assert area.min()>0
    tex=any(m.name.startswith('tripo_') for m in m.materials)
    sheet='Arms' if (tex and n not in ('QY_Head_H35','QY_Neck')) or n.startswith(('QY_Facing','QY_Lining')) else 'Portrait'
    category='Head' if n=='QY_Head_H35' else ('Cloth' if sheet=='Arms' else 'Detail')
    slots=['Head' if '5def688b' in mat.name else 'Cloth' if mat.name.startswith('tripo_') else 'Detail' for mat in m.materials]
    if tex:
        uv=np.array([t.uv[:] for t in m.uv_layers.active.data],'f')*2048
        if n[3:] in edges:
            e=edges[n[3:]].reshape(-1,2)
            uv[-len(e):]=e+[2300,0]
    else:
        # Parameterize the full detail piece, keeping original face and loop order.
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
        bpy.context.view_layer.objects.active=o
        layer=m.uv_layers.new(name='Trial',do_init=False)
        m.uv_layers.active=layer
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=.99,island_margin=.002,margin_method='FRACTION',scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        uv=np.array([l.uv[:] for l in m.uv_layers.active.data],'f')*max(128,2.8*np.sqrt(len(f)))
    if n+'_faces' in z and n!='QY_Head_H35' and (n=='QY_Neck' or not tex):
        uv=z[n].reshape(-1,2).copy()
    if n=='QY_Head_H35':
        # Retain the approved face charts and their split edges; repack the remainder independently.
        uv[loops[z[n+'_faces']]]=z[n]+[8192,0]
    verts=uv[loops].astype(float)
    t=np.linalg.det(verts[:,1:]-verts[:,:1])*.5
    pack[n]=uv
    pack[n+'_loops']=loops
    pack[n+'_faces']=ix
    pack[n+'_slots']=np.array([slots.index(slots[p.material_index]) for p in m.polygons],'i')
    pack[n+'_mm2']=area.astype('f')
    meta[n]=dict(sheet=sheet,source=slots,tex=tex,tri=len(f),total_mm2=float(area.sum()),px2=float(abs(t).sum()),bad=int((t<=0).sum()),small=int((abs(t)<1).sum()))
    if tex:print(n,len(f),int(abs(t).sum()),int((t<=0).sum()),int((abs(t)<1).sum()))
np.savez_compressed(out/'input.npz',**pack)
(out/'input.json').write_text(json.dumps(meta,indent=2)+'\n')
