import sys,csv,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from functools import lru_cache
out=Path(__file__).resolve().parent
tmp=Path('Saved/Anim03/Arc')
def read(path):
    f=Path(path)
    assert hashlib.sha256(f.read_bytes()).hexdigest()==json.loads((out/'chain.json').read_bytes())['sources'][f.name]
    return json.loads(f.read_bytes())
post=read('../ENV-03/Handoff/ENV03/C3/SM_TrainingTarget.json')
hands=read('../TA-10/SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Hand02_closed.json')['hands']
trees={k:BVHTree.FromPolygons(v['vertices_cm'],v['triangles'],all_triangles=True) for k,v in post['parts'].items()}
assert sum(v['triangle_count'] for v in post['parts'].values() if v['structural'])==4792
shapes=dict(np.load(tmp/'hands.npz'))
@lru_cache(None)
def touch(idx,side,x,y,yaw,z,solid=True):
    p=shapes[f'arr_{idx}']
    a=math.radians(yaw)
    c,s=math.cos(a),math.sin(a)
    u,v=p[:,1]-y,x-p[:,0]
    coords=np.column_stack([c*u+s*v,c*v-s*u,p[:,2]+z])
    j=0
    counted,decor,hit=[],[],[]
    for label in ['Palm','Index','Middle','Pinky','Ring','Thumb']:
        part=hands[side][label]
        n=len(part['vertices'])
        limb=BVHTree.FromPolygons(coords[j:j+n].tolist(),part['triangles'],all_triangles=True)
        j+=n
        for key,tree in trees.items():
            if limb.overlap(tree):
                if post['parts'][key]['structural']:
                    counted.append(label)
                    hit.append(key)
                else:decor.append(key)
    assert j==len(p)
    return sorted(set(counted)),sorted(set(hit)),sorted(set(decor))
def gate(i,x,y):
    a=math.radians(65 if i==3 else 55)
    c,s=math.cos(a),math.sin(a)
    d=math.hypot(x,y)
    if d>136.00001:return False
    if x>=d*c:return True
    t=max(0,min(110,x*c+abs(y)*s))
    return math.hypot(x-t*c,abs(y)-t*s)<=26.00001
with (out/'matrix.csv').open('w',newline='') as f:
    write=csv.writer(f,lineterminator='\n').writerow
    write(['alt','case','start','angle','i','endForward','endRight','styleD','yaw','airStart','z','clear','r110','parts','solid','decor','pass'])
    for ver,mode,start,a,i,x,y,d,yaw,air,z,clear,idx in json.loads((tmp/'cases.json').read_bytes()):
        counted,hit,decor=touch(idx,'hand_r' if i==2 else 'hand_l',x,y,yaw,z)
        g=gate(i,x,y)
        ok=g and clear and ('Palm' in counted or len(counted)>=2)
        write([ver,mode,start,a,i,round(x,5),round(y,5),round(d,5),round(yaw,4),air,round(z,4),clear,int(g),'|'.join(counted),'|'.join(hit),'|'.join(decor),int(ok)])
print(touch.cache_info())
