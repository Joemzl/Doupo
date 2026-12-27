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
out=Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False)
boots=runpy.run_path(str(root/'body_boot.py'))
boots['apply'](obs,root)
change=runpy.run_path(str(root/'body_seam.py'))
mapping,dots=change['apply'](obs)
np.savez_compressed(out/'Seam04.npz',**mapping)
prep,color=runpy.run_path(str(root/'face_zone02.py'))['callbacks']()
for o in meshes:prep(o)
group=bpy.data.collections.new('ART29_Body04')
body=bpy.data.scenes.new('Body04')
body.collection.children.link(group)
body.view_settings.view_transform='Standard'
index={}
keys=set()
for o in meshes:
    o.modifiers.clear()
    o.animation_data_clear()
    o.parent=None
    o.constraints.clear()
    m=o.data
    if m.shape_keys:
        m.shape_keys.animation_data_clear()
        for k in m.shape_keys.key_blocks:
            k.value=0
            if k.name!='Basis':keys.add(k.name)
    group.objects.link(o)
    vert=np.array([v.co[:] for v in m.vertices])
    edge=np.array([e.index for e in m.edges if e.use_edge_sharp],dtype='i')
    record=dict(vertices=len(vert),polygons=len(m.polygons),triangles=len(m.loops)-2*len(m.polygons),keys=[k.name for k in m.shape_keys.key_blocks][1:] if m.shape_keys else [],groups=[g.name for g in o.vertex_groups],sharp=len(edge))
    record['id_map']='BootMap.npz' if o.name in boots['pieces'] else 'identity'
    record['point_sha256']=hashlib.sha256(vert.astype('f').tobytes()).hexdigest()
    record['loop_sha256']=hashlib.sha256(np.array([l.vertex_index for l in m.loops],'i').tobytes()).hexdigest()
    index[o.name]=record
for im in selected:
    if not im.packed_file:im.pack()
    im.filepath_raw='//'+im.name+'.png'
assert len(index)==63 and len(keys)==39
summary=dict(parts=index,keys=sorted(keys),seam_min_dot=dots)
(out/'Parts.json').write_text(json.dumps(summary,indent=1)+'\n')
bpy.data.libraries.write(str(out/'Body04.blend'),{body},fake_user=True,compress=True)
print('GEOMETRY EXPORTED',len(index),len(keys))
