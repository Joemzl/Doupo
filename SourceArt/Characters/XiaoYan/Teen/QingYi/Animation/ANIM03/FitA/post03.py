import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contact import *
from collections import Counter
ue3=load('UE03','5c7ec6b2bff349bf2094826bec6e53b64f48984b1070ae9e11b045ffd8f5e385',5364)
def triangles(post):
    a=post[1][post[2]]
    return Counter(t.tobytes() for t in a)
def info(counter):
    if not counter:return dict(count=0)
    xyz=np.concatenate([np.frombuffer(k).reshape(-1,3) for k in counter])*100
    return dict(count=sum(counter.values()),min=xyz.min(axis=0).tolist(),max=xyz.max(axis=0).tolist())
def compare():
    a,b=triangles(ue2),triangles(ue3)
    row=dict(UE02=ue2[-1],UE03=ue3[-1],shared=info(a&b),removed=info(a-b),added=info(b-a))
    # Scan the camera-facing envelope independently of individual poses, 1 mm spacing.
    differences=[]
    samples=0
    def front(post,x,z):
        p=post[0].ray_cast(Vec((x*.001,.6,z*.001)),Vec((0,-1,0)),1)[0]
        return p.y*100 if p!=None else None
    silhouette=0
    for x in range(-260,261):
        for z in range(880,1201):
            a0,b0=front(ue2,x,z),front(ue3,x,z)
            if a0==None or b0==None:
                silhouette+=int(a0!=b0)
                continue
            samples+=1
            if abs(a0-b0)>.0001:differences.append([x*.1,z*.1,b0-a0])
    row['face1mm']=dict(both=samples,onlyOne=silhouette,changed=len(differences))
    if differences:
        v=np.array(differences)
        row['face1mm'].update(min=v.min(axis=0).tolist(),max=v.max(axis=0).tolist(),peak=max(differences,key=lambda p:abs(p[2])))
    print(row['face1mm'],flush=True)
    data=json.loads((here/'contact.json').read_text())
    runs=[]
    for item in data['normal']:
        i,d=item['i'],item['d']
        k='Punch'+str(i)
        v,_=shape(k)
        runs.append([k,d,0,item['original'][0],gap(v,d,ue3)])
        if d>112:continue
        for dt in range(-3,4):
            x,_=shape(k,dt/60,d)
            runs.append(['Short'+str(i),d,dt,item['after'][dt+3],gap(x,d,ue3)])
    for i,d,g in data['sweep']:
        v,_=shape('Punch'+str(i),near=d)
        runs.append(['Mix'+str(i),d,0,g,gap(v,d,ue3)])
    for i,angle,_,y,g,*rest in data['angles']:
        v,_=shape('Punch'+str(i))
        lunge=(32,26,42)[i-1]
        x=(108+lunge)*math.cos(math.radians(angle))-lunge
        runs.append(['Angle'+str(i),angle,0,g,gap(v,x,ue3,-(108+lunge)*math.sin(math.radians(angle))*.01)])
    diff=[r for r in runs if r[-1]!=r[-2]]
    row.update(samples=len(runs),diff=diff)
    print(len(runs),len(diff),diff[:3])
    (here/'UE03.json').write_text(json.dumps(row,indent=2)+'\n')
if __name__=='__main__':compare()
