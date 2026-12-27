import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trialb import *
with bpy.data.libraries.load(str(out/'Swing.blend')) as (a,b):
    b.actions=list(a.actions)
ad=rig.animation_data_create()
for action in b.actions:
    ad.action=action
    ad.action_slot=action.slots[0]
    k=action.name[5:]
    d=action['duration_s']
    meta[k]=dict(duration_s=d)
    seq=baked[k]=[]
    for j in range(round(d*60)+1):
        s.frame_set(1+j)
        assert rig.matrix_world.is_identity and P['root'].matrix_basis.is_identity
        seq.append({bone.name:(bone.rotation_quaternion.normalized(),bone.location.copy()) for bone in P})
ad.action=None
def read(t,new):
    if not new or t>=1.1:return at(t)
    return get('RunStartClear',t) if t<.2 else get('RunClear',(t+.1)%.6)
def verify():
    summary={}
    with (out/'swing.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['version','seconds','shoulderX','shoulderY','shoulderZ','elbowX','elbowY','elbowZ','wristX','wristY','wristZ','fold','advance_mm','intersections','pairs'])
        for new in [0,1]:
            last=None
            peak=miss=0
            for j in range(157):
                t=j/120
                p=read(t,new)
                val=put(p,t)
                if new:
                    src=at(t)
                    assert all(abs(a.normalized().dot(src[n][0].normalized()))>.999999 and (v-src[n][1]).length<1e-6 for n,(a,v) in p.items() if n!='upperarm_l'),(j,[(n,abs(a.normalized().dot(src[n][0].normalized())),(v-src[n][1]).length) for n,(a,v) in p.items() if abs(a.normalized().dot(src[n][0].normalized()))<=.999999 or (v-src[n][1]).length>=1e-6])
                v=wrist()
                x=P['hand_l'].head.copy()
                step=(x-last).length*1000 if last else 0
                peak=max(peak,step)
                last=x
                hit=cross()
                miss+=int(bool(hit))
                if new and hit:print('residual',j,hit,flush=True)
                write([new,round(t,8),*v,val[-1],round(step,3),sum(hit.values()),json.dumps(hit)])
            print('new',new,'max',peak,'hits',miss,flush=True)
    for a,u,b,v in [('RunStartClear',.20,'RunClear',.30),('RunClear',.60,'RunClear',0),('RunClear',0,'RunStop',0)]:
        def position(k,t):
            apply(get(k,t),[.58,.58])
            return P['hand_l'].head.copy()
        print(a,u,b,v,'mm',(position(a,u)-position(b,v)).length*1000)
if __name__=='__main__':verify()
