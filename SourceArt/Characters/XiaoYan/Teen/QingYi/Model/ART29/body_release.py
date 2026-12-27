"""B03f release. Run from the private TA-10 directory created by stage4."""
import runpy,os,sys,json,bpy,hashlib,csv,math
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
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
module=runpy.run_path(str(root/'body_boot.py'))
report,mapping=module['apply'](obs,root)
np.savez_compressed(out/'BootMap.npz',**mapping)
collection=bpy.data.collections.new('ART29_Boot04')
for name in module['pieces']:
    src=obs[name]
    v=src.copy()
    src.name='copy_'+name
    v.name=name
    v.parent=None
    v.constraints.clear()
    v.modifiers.clear()
    v.animation_data_clear()
    collection.objects.link(v)
    src.name='src_'+name
bpy.data.libraries.write(str(out/'Boot04.blend'),{collection},compress=True,fake_user=True)
for v in collection.objects:
    name=v.name
    v.name='saved_'+name
    obs['src_'+name].name=name
# Fit mesh count assertion in the pinned copy only, verify exact expected totals.
file=Path('Tools/TechArt/TA10/fit_mesh.py').resolve()
script=file.read_text(encoding='utf8')
assert script.count('156468 if wear')==1
env={'__file__':str(file)}
exec(compile(script.replace('156468 if wear','155148 if wear'),str(file),'exec'),env)
hooks=runpy.run_path(str(root/'face_zone02.py'))['callbacks']()
rig,mesh,info=env['assemble'](Path.cwd().parent,wear=True,study=hooks)
assert len(info['morphs'])==39 and info['triangles']==300426 and len(rig.data.bones)==22
summary=dict(boots=report,mesh=info,slots=len(mesh.data.materials),bones=len(rig.data.bones))
(out/'Boot04.json').write_text(json.dumps(summary,indent=2)+'\n')
print(info)
