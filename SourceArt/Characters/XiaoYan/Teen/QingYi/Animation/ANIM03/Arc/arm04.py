import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import arc as api
import build as b
import ast
api.P=b.P
angle=12 if '--twelve' in sys.argv else 14
filename=out/('Hem04Twelve.blend' if angle==12 else 'Hem04Arm.blend')
tree=ast.parse((out/'swing.py').read_text('utf8'))
tree.body=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name=='swing']
exec(compile(tree,'swing.py','exec'))
def arm(k,t):
    p=swing('Run',t) if k=='Run' else get(k,t)
    phase=(t-.3)%.6 if k=='Run' else .30
    weight=ease(phase/.077)*ease((.425-phase)/.143)
    if k=='RunStop':weight*=ease((.067-t)/.067)
    if weight:
        axis=worldq('pelvis',p)@Vec((0,-1,0))
        n='upperarm_r'
        setworld(n,p,Quaternion(axis,math.radians(-angle*weight))@worldq(n,p))
    return p
clips=[]
for k,d in [('Run',.6),('RunStop',.2)]:
    clips.append(b.author(k+'Hem04',d,lambda t:arm(k,t)))
b.ad.action=None
b.restcheck()
b.ad.action=clips[0]
b.ad.action_slot=clips[0].slots[0]
b.s.frame_start,b.s.frame_end=1,37
b.s.frame_set(31)
b.s['ANIM03_rig']=b.sha(b.ta)
bpy.ops.wm.save_as_mainfile(filepath=str(filename),compress=True)
