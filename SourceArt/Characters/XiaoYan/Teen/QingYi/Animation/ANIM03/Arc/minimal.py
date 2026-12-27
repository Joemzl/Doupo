import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import arc as api
import build as b
api.P=b.P
def swing(k,t):
    p=get(k,t)
    u=t if k=='Run' else t+.10
    w=ease((u-.046)/.115)*ease((.464-u)/.137)
    if k=='RunStart':w*=ease((t-.098)/.094)
    # Lift the entire left arm about the forward axis of the animated pelvis.
    if w:
        axis=worldq('pelvis',p)@Vec((0,-1,0))
        n='upperarm_l'
        setworld(n,p,Quaternion(axis,math.radians(16.0*w))@worldq(n,p))
    return p
clips=[]
for k,d in [('Run',.6),('RunStart',.2)]:
    clips.append(b.author(k+'CloseArm',d,lambda t:swing(k,t)))
b.ad.action=None
b.restcheck()
b.ad.action=clips[0]
b.ad.action_slot=clips[0].slots[0]
b.s.frame_start,b.s.frame_end=1,37
b.s.frame_set(16)
b.s['ANIM03_rig']=b.sha(b.ta)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'CloseArm.blend'),compress=True)
