import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
from functools import lru_cache
import csv
# Direction of player input is fixed throughout each case. Local -Y is forward.
def topology(i):
    names=['Palm']+['Digit_'+k for k in ['Index','Middle','Pinky','Ring','Thumb']]
    faces=[]
    group=[]
    off=0
    for n in names:
        o=obs[n+('_R' if i==2 else '_L')]
        tri=np.empty((len(o.data.polygons),3),dtype=np.int32)
        o.data.polygons.foreach_get('vertices',tri.ravel())
        faces.append(tri+off)
        group.extend([n]*len(tri))
        off+=len(o.data.vertices)
    return np.concatenate(faces).tolist(),group
geometry={i:topology(i) for i in [1,2,3]}
@lru_cache(maxsize=4096)
def points(i,d,t):
    return sample_hand(i,d,t).astype(float)*100
def surface(i,p,x,y,yaw=0):
    a=math.radians(yaw)
    u,v=math.cos(a),math.sin(a)
    coords=(p+np.array([y,x,0]))@np.array([[u,v,0],[-v,u,0],[0,0,1]])*.01
    faces,groups=geometry[i]
    tree=BVHTree.FromPolygons(coords.tolist(),faces,all_triangles=True)
    pairs=tree.overlap(ue3[0])
    touched=sorted({groups[a] for a,b in pairs})
    return len(pairs),','.join(touched)
def sector(i,x,y,r):
    half=math.radians(65 if i==3 else 55)
    d=math.hypot(x,y)
    if d>r+26.00001:return False
    if x>=d*math.cos(half):return True
    u=max(0,min(r,x*math.cos(half)+abs(y)*math.sin(half)))
    return math.hypot(x-u*math.cos(half),abs(y)-u*math.sin(half))<=26.00001
def advance(i,x,y,stop):
    # Slide(...,false), free of wall and rocks. No tangential slide on attack.
    x1=x-[32,26,42][i-1]
    if abs(y)<stop and x>0:x1=max(x1,min(x,math.sqrt(stop*stop-y*y)))
    return x1
def test(i,x,y,yaw,dx):
    d=round(math.hypot(x,y),6)
    p=points(i,min(108,d),hit(i))
    n,part=surface(i,p,x,y,yaw)
    gate=[int(sector(i,x,y,r)) for r in (110,70,82)]
    # At resolve the root goes x+dx -> x. Trace actual hand vertices through the same translation.
    # Never promote a lone sweep query to a confirmed end contact.
    trace=False
    if dx>0 and abs(y)<37:
        a=math.radians(yaw)
        u,v=math.cos(a),math.sin(a)
        direction=Vec((v,-u,0))
        start=(p+np.array([y,x+dx,0]))@np.array([[u,v,0],[-v,u,0],[0,0,1]])*.01
        trace=any(ue3[0].ray_cast(Vec(q),direction,dx*.01)[0]!=None for q in start)
    return [i,round(x,4),round(y,4),d,round(dx,4),*gate,int(trace),int(n>0),part]
def scan():
    rows=[]
    for d in (66,82,95,108):
        for j in range(-36,37):
            a=j*.5
            x,y=d*math.cos(math.radians(a)),d*math.sin(math.radians(a))
            for i in (1,2,3):rows.append(['fixed',d,a,*test(i,x,y,0,0)])
    for stop in (66,108):
        for j in range(-48,49):
            a=j*.25
            x,y=140*math.cos(math.radians(a)),140*math.sin(math.radians(a))
            for i in (1,2,3):
                x1=advance(i,x,y,stop)
                rows.append(['start140',stop,a,*test(i,x1,y,a,x-x1)])
                x=x1
    for start in range(135,171):
        x=advance(1,start,0,66)
        rows.append(['far',start,0,*test(1,x,0,0,start-x)])
    with (out/'strike.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['case','d_or_stop','angle','punch','forward','right','center','lunge','r110','r70','r82','sweep','mesh','parts'])
        w.writerows(rows)
    for mode,d in [('fixed',d) for d in (66,82,95,108)]+[('start140',66),('start140',108)]:
        sub=[row for row in rows if row[:2]==[mode,d]]
        for i in (1,2,3):
            valid=[row[2] for row in sub if row[3]==i and row[-2]]
            print(mode,d,i,min(valid),max(valid),len(valid),flush=True)
    print('sweep only',sum(row[-3] and not row[-2] for row in rows))
    print('straight',[r[1] for r in rows if r[0]=='far' and r[-2]])
if __name__=='__main__':scan()
