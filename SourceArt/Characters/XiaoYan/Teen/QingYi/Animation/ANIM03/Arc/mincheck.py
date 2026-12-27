import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hemcheck import *
with bpy.data.libraries.load(str(out/'CloseArm.blend')) as (a,b):
    assert set(a.actions)=={'A_QY_RunStartCloseArm','A_QY_RunCloseArm'}
    b.actions=list(a.actions)
for action in b.actions:
    ad.action=action
    ad.action_slot=action.slots[0]
    k=action.name[5:].replace('CloseArm','Clear')
    seq=baked[k]=[]
    for j in range(round(action['duration_s']*60)+1):
        s.frame_set(1+j)
        assert rig.matrix_world.is_identity and P['root'].matrix_basis.is_identity
        seq.append({bone.name:(bone.rotation_quaternion.normalized(),bone.location.copy()) for bone in P})
ad.action=None
with (out/'closearm.csv').open('w',newline='') as f:
    write=csv.writer(f,lineterminator='\n').writerow
    write(['i120','wristX','wristY','wristZ','fold','hand','sleeve','forearm'])
    for i in range(157):
        hip=solve(i/120,18)
        hits=cross()
        def tree(n):return BVHTree.FromObject(obj[n],bpy.context.evaluated_depsgraph_get())
        surf=[tree(n) for n in pieces]
        def count(name):
            tr=tree('QY_'+name)
            return sum(len(t.overlap(tr)) for t in surf)
        row=[sum(hits.values()),count('Cuff_L'),count('Forearm_L')]
        if any(row):print(i,row,hits,flush=True)
        write([i,*wrist()[-3:],hip[-1],*row])
print(sha(out/'CloseArm.blend'))
