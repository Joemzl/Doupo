import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hem04 import *
hem('Hem04')
angle=12 if '--twelve' in sys.argv else 14
filename=out/('Hem04Twelve.blend' if angle==12 else 'Hem04Arm.blend')
with bpy.data.libraries.load(str(filename)) as (src,dst):
    assert set(src.actions)=={'A_QY_RunHem04','A_QY_RunStopHem04'}
    dst.actions=list(src.actions)
ad=rig.animation_data_create()
for a in dst.actions:
    ad.action=a
    ad.action_slot=a.slots[0]
    k=a.name[5:]
    d=a['duration_s']
    meta[k]=dict(duration_s=d)
    seq=baked[k]=[]
    for j in range(round(d*60)+1):
        s.frame_set(1+j)
        assert rig.matrix_world.is_identity and P['root'].matrix_basis.is_identity
        p={bone.name:(bone.rotation_quaternion.normalized(),bone.location.copy()) for bone in P}
        seq.append(p)
        original=get('RunClear' if k=='RunHem04' else 'RunStop',j/60)
        assert all(abs(q.dot(original[n][0]))>.999999 and (v-original[n][1]).length<1e-6 for n,(q,v) in p.items() if n!='upperarm_r')
ad.action=None
def dual(t):
    if t<.2:return read(t,True)
    if t<1.1:return get('RunHem04',(t+.1)%.6)
    return get('RunStopHem04',t-1.1)
def assess():
    with (out/('hem04twelve.csv' if angle==12 else 'hem04arm.csv')).open('w',newline='') as file:
        w=csv.writer(file,lineterminator='\n').writerow
        w(['clip','i','L','armL','R','armR','lx','ly','lz','rx','ry','rz','gap','details'])
        for k in ['direct','RunLeft','RunRight','RunBack']:
            hit=[]
            for i in range(157 if k=='direct' else 73):
                t=i/120
                for a in ([0] if k=='direct' else [t/.6,1-t/.6,.5]):
                    p=dual(t) if k=='direct' else blend(get('RunHem04',t),get(k,t),a)
                    result=values(p,t if k=='direct' else .5)
                    if any(result[:4]):hit.append(i)
                    w([k if k=='direct' else k+'_'+str(round(a,5)),i,*result])
            print(k,len(hit),hit[:16],flush=True)
if __name__=='__main__':assess()
