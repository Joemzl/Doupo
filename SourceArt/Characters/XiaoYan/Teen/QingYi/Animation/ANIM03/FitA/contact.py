import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import *
import struct,csv
env=Path('../ENV-03/SourceArt/Environments/XiaoFamily/HillCourt/Moonlit')
def load(level,h,count):
    f=env/level/'SM_TrainingTarget.glb'
    assert sha(f)==h
    raw=f.read_bytes()
    end=20+struct.unpack_from('<I',raw,12)[0]
    info=json.loads(raw[20:end])
    def array(i):
        v=info['bufferViews'][info['accessors'][i]['bufferView']]
        return np.frombuffer(raw,'<f4' if i!=4 else '<u4',v['byteLength']//4,end+8+v['byteOffset']).reshape(-1,3)
    verts=array(0)[:,[0,2,1]]*np.array([-1,1,1])
    faces=array(4).tolist()
    assert len(faces)==count
    return BVHTree.FromPolygons(verts.tolist(),faces,all_triangles=True),verts,faces,array(2),h
ue2=load('UE02','890f50351b7cbbe1789834550534a4616855122cedcc3fe788a783f10ac0d730',6132)
ue1=load('UE01','1cde721d453ed6e58ae69754111bfd061eabba48b038ca6bbdc9228b3e65350b',8676)
def hand(side):
    names=['Palm_'+side]+['Digit_'+x+'_'+side for x in ('Index','Middle','Pinky','Ring','Thumb')]
    return np.concatenate([xyz(n) for n in names])
def band(pts):
    f=-pts[:,1].min()
    tips=pts[-pts[:,1]>f-.0200001]
    return [round(float(x)*100,3) for x in (f,-tips[:,0].mean(),tips[:,2].min(),tips[:,2].max(),pts[:,2].min(),pts[:,2].max())]
def gap(pts,d,post=ue2,dx=0):
    front=[]
    for x,y,z in pts.tolist():
        q=post[0].ray_cast(Vec((x-dx,.60,z)),Vec((0,-1,0)),1)[0]
        if q!=None:front.append((d+100*(y-q.y),-100*x,100*z))
    return round(min(front)[0],4) if front else None
def shape(k,off=0,near=None,begin=.28):
    base=k.removeprefix('Air')
    h=meta[k]['contact_s']
    side='L' if base in ('Punch1','Punch3') else 'R'
    if near!=None:apply(*close(int(k[-1]),near,h+off))
    elif k in air:
        t=begin+h+off
        p,w,m=timeline('Jump',t)
        apply(blend(p,get(k,h+off),1,upper),hands(base,h+off))
    else:play(k,h+off)
    return hand(side),side
def scan():
    rows=[]
    for k in single+air:
        for begin in ([.055,.28] if k in air else [0]):
            v,side=shape(k,begin=begin)
            z=100*jump(begin+meta[k]['contact_s']) if k in air else 0
            rows.append([k,begin,meta[k]['contact_s'],side,*band(v),*band(xyz('Palm_'+side))[:4],round(z,3),*[round(z+b,3) for b in band(v)[2:4]]])
    with (here/'bands.csv').open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['clip','start_s','contact_s','side','reach','right','face_low','face_high','hand_low','hand_high','palmReach','palmRight','palmLow','palmHigh','jumpZ','worldLow','worldHigh'])
        w.writerows(rows)
    result=dict(mesh=sha(file),UE02=ue2[-1],UE01=ue1[-1],normal=[],angles=[],sweep=[])
    for i in (1,2,3):
        k='Punch'+str(i)
        v,side=shape(k)
        for d in sorted(set([66,82,95,108,112,136,137])):
            a=[gap(v,d),gap(v,d,ue1)]
            row=dict(i=i,d=d,original=a,hit=[d<=x+26 for x in (110,70,82)])
            if d<=112:
                alt,_=shape(k,near=d)
                row.update(close=[gap(alt,d),gap(alt,d,ue1)],band=band(alt),after=[gap(shape(k,dt/60,d)[0],d) for dt in (-3,-2,-1,0,1,2,3)])
            result['normal'].append(row)
        for d in range(66,113):
            pts,_=shape(k,near=d)
            result['sweep'].append([i,d,gap(pts,d)])
        # Hold facing and aim direction, move target laterally from the original line.
        for angle in (0,-3,3,-5,5,-10,10,-15,15,-20,20,-30,30,-45,45,-60,60):
            lunge=(32,26,42)[i-1]
            dist=108+lunge
            r=math.radians(angle)
            x=dist*math.cos(r)-lunge
            y=dist*math.sin(r)
            radius=math.hypot(x,y)
            def hit(reach):
                half=math.radians(65 if i==3 else 55)
                if radius>reach+26.00001:return False
                if x>=radius*math.cos(half):return True
                dot=min(reach,max(0,x*math.cos(half)+abs(y)*math.sin(half)))
                return math.hypot(x-dot*math.cos(half),abs(y)-dot*math.sin(half))<=26.00001
            pts=v+np.array([y,x,0])*.01
            nearest=min(ue2[0].find_nearest(Vec(p))[3] for p in pts)*100
            result['angles'].append([i,angle,round(radius,3),round(y,3),gap(v,x,ue2,-y*.01),round(nearest,3),hit(110),hit(70),hit(82)])
    (here/'contact.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':scan()
