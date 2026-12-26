from pathlib import Path
import json,sys,subprocess,hashlib
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[5]
stage=root/'Saved'/'Studio'
src=stage/'Input'
tools=root/'.agents/skills/create-game-assets/scripts'
summary={}
for name,size in [('T_Overlook','8192x2048'),('T_Spray','1024x1024'),('T_Bark','1024x1024'),('T_Crown','1024x1024'),('T_Grain','1024x1024'),('T_Crag','1024x1024'),('T_Loam','2048x2048')]:
    p=src/(name+'.png')
    report=json.loads(subprocess.check_output([sys.executable,str(tools/'asset_report.py'),str(p),'--expect-size',size,*(['--require-alpha'] if name=='T_Spray' else []),'--json']))
    assert report['ok'] and report['assets'][0]['has_alpha']==(name=='T_Spray')
    item=report['assets'][0]
    item.update(path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    summary[name]=item
subprocess.run([sys.executable,str(tools/'build_preview_sheet.py'),*map(str,sorted(src.glob('*.png'))),'--out',str(stage/'Swatches.png'),'--columns','2','--cell-size','320'],check=True)
sky=np.asarray(Image.open(src/'T_Overlook.png'))
assert np.array_equal(sky[:,0],sky[:,-1])
summary['T_Overlook']['wrap']='left and right RGB columns identical'
summary['T_Overlook']['source']=(src/'matte.sha256').read_text()
assert summary['T_Overlook']['source']=='3cea8039187118c68797ee4abc175ccec730a44d159ac39a06e003711c24f255'
(stage/'textures.json').write_text(json.dumps(summary,indent=2))
