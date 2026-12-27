"""Run python -B from ANIM-03. No engine, no previous-frame sockets."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.spatial.transform import Rotation
out=Path(__file__).resolve().parent
ta=Path('../TA-10/SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE')
def read(f):return json.loads(f.read_bytes())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
doc=read(out/'chain.json')
ref=doc['ref_wxyz']
file=ta/'Hand02_closed.json'
assert digest(file)==doc['sources'][file.name]
hands=read(file)['hands']
def rot(q):return Rotation.from_quat(q).as_matrix()
def mix(a,b,t):
    a,b=np.array(a),np.array(b)
    dot=np.dot(a[:4],b[:4])
    if dot<0:b[:4]*=-1
    r=a+t*(b-a)
    if abs(dot)<.99999:
        u=np.arccos(abs(dot))
        r[:4]=(a[:4]*np.sin((1-t)*u)+b[:4]*np.sin(t*u))/np.sin(u)
    r[:4]/=np.linalg.norm(r[:4])
    return r
def base(k,t):
    clip=doc['base'][k]
    f=clip['pelvis']
    x=np.clip(t/clip['duration'],0,1)*(len(f)-1)
    j=min(int(x),len(f)-2)
    return mix(f[j],f[j+1],x-j)
def pose(i,x,k):
    table=doc['tracks']
    if k=='ground':
        d=np.clip(x,66,108)
        nodes=doc['nodes']
        a,b=next((a,b) for a,b in zip(nodes,nodes[1:]) if d<=b)
        p=[mix(u,v,(d-a)/(b-a)) for u,v in zip(table[f'Arc{i}_{a:03}'],table[f'Arc{i}_{b:03}'])]
        p[0]=table[f'Punch{i}'][0]
    elif k=='air':
        p=table[f'AirPunch{i}'].copy()
        t=x+doc['hit_s'][i-1]
        v=t-.55
        w=np.clip((v-.1)/.1,0,1)
        p[0]=base('Jump',t) if v<0 else mix(base('Land',v),base('Idle',v),w*w*(3-2*w))
    else:p=table[f'Punch{i}']
    world={'root':(np.eye(3),np.zeros(3),np.zeros(3))}
    for key,parent,h,local in zip(doc['order'],doc['parent'],doc['bind'],p):
        r,t,u=world[parent]
        world[key]=(r@rot(local[:4]),t+r@(np.array(h)-u+local[4:]),np.array(h))
    return world
def skin(i,x,k):
    world=pose(i,x,k)
    side='_r' if i==2 else '_l'
    def transform(n,points):
        r,t,_=world[n]
        q=ref[n]
        return np.array(points)@rot(q[4:]+[q[3]]).T@r.T+t
    name='hand'+side
    parts=hands[name]
    vertices=[]
    for label in ('Palm','Index','Middle','Pinky','Ring','Thumb'):
        part=parts[label]
        pts=transform(name,part['vertices'])
        for j,n,w,*v in part.get('other_weights',[]):
            pts[j]+=w*(transform(n,v)-pts[j])
        vertices.append(pts)
    return np.vstack(vertices),np.array([world[b+side][1] for b in ('upperarm','lowerarm','hand')])
if __name__=='__main__':
    report=[]
    for r in read(out/'readback.json'):
        p,q=skin(r['i'],r['x'],r['k'])
        err=lambda z:float(np.linalg.norm(z,axis=1).max())
        report.append([err(q-r['joints']),err(p[::87]-r['probes']),abs(p[:,0].max()-r['band'][0])])
    peak=np.array(report).max(axis=0)
    print('cases, max_joint_cm, max_probe_cm, max_front_vs_rounded_cm',len(report),*peak)
    assert max(peak)<.001
    print('Stock front',*[round(skin(i,0,'stock')[0][:,0].max(),5) for i in (1,2,3)])
