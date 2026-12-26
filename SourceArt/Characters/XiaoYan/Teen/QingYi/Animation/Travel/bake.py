"""Local TA-09 animation-only FBX rehearsal. Does not touch any UE packages."""
from pathlib import Path
import sys,bpy,runpy,hashlib,json
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
export=here.parents[1]/'Rig/export.py'
if not export.exists():export=Path('../TA-09')/export.relative_to(Path.cwd())
api=runpy.run_path(str(export.resolve()))
out=here/'_work/bake'
out.mkdir(parents=True,exist_ok=True)
names=['A_QY_RunLeft','A_QY_RunRight','A_QY_RunBack']
animate=api['animate']
animate.__globals__.update(NAMES=names,OUT=out)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=60
rig=api['API']['build_rig']()
rig.data.transform(api['T'])
api['select'](rig)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.object.mode_set(mode='OBJECT')
scene.unit_settings.scale_length=.01
bpy.context.view_layer.update()
source=here/'XiaoYan_Teen_QingYi_Travel.blend'
clips=animate(source,rig,scene)
assert set(clips)==set(names)
report={'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'export':hashlib.sha256(export.read_bytes()).hexdigest()}
for name,c in clips.items():
 assert (out/(name+'.fbx')).stat().st_size>0
 assert c['steps']==36 and len(c['poses'])==37 and c['contact']==-1
 assert len(c['poses'][0])==22
 seam=max(abs(x-y) for k,v in c['poses'][0].items() for x,y in zip(v,c['poses'][-1][k]))
 assert seam<.001
 report[name]={'seam_cm':seam,'samples':37,'ankles_cm':{k:[p[k] for p in c['poses']] for k in ['foot_l','foot_r']}}
(here/'bake_check.json').write_text(json.dumps(report,separators=(',',':'))+'\n','utf8')
