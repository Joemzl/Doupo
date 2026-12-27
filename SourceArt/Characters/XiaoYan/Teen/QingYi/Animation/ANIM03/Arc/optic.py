"""Screen-space controls for the three actual Wear3 paths. No writes to another task."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stance import *
files=[base/'Wear3'/name for name in ['Player.log','Flank.log']]
def views(path):
    rows=read(path)
    for s in path.read_text('utf8',errors='ignore').splitlines():
        m=re.search(r'M1Sample frame=(\d+).*?eye=\(([^)]+)\) yaw=([-\d.]+) pitch=([-\d.]+)',s)
        if m:
            r=rows[int(m[1])]
            r['eye']=tuple(map(float,m[2].split(',')))
            r['yaw']=float(m[3])
            r['pitch']=float(m[4])
    return rows
a,b=map(views,files)
def turn(t):return (t+180)%360-180
def project(r,yaw):
    angle=math.radians(yaw)
    sn,cs=math.sin(angle),math.cos(angle)
    slope=math.radians(r['pitch'])
    v,w=math.cos(slope),math.sin(slope)
    delta=math.radians(yaw-r['yaw'])
    c,s=math.cos(delta),math.sin(delta)
    u0,v0,_=r['p']
    x0,y0,z0=r['eye']
    ex=u0+c*(x0-u0)-s*(y0-v0)
    ey=v0+s*(x0-u0)+c*(y0-v0)
    f=480/math.tan(math.radians(34))
    def uv(pt):
        x,y,z=pt[0]-ex,pt[1]-ey,pt[2]-z0
        d=x*cs+y*sn
        k=f/(d*v+z*w)
        return 640+(y*cs-x*sn)*k,360-(z*v-d*w)*k
    tx,ty=r['target']
    return [uv(t) for t in [(u0,v0,0),(u0,v0,172),(tx,ty,0),(tx,ty,160),(tx,ty,104)]]
with (out/'optic.csv').open('w',newline='') as file:
    wr=csv.writer(file,lineterminator='\n').writerow
    wr(['start','frame','d','pathDelta','view','yaw','degStep','playerX','playerY','headX','headY','baseX','baseY','topX','topY','ropeX','ropeY'])
    for start in (312,612,672):
        for tag in ['original','fixed','spread']:
            z=[]
            yaw0=a[start-1]['yaw']
            yaw1=a[start+13]['yaw']
            last=b[start-1]['yaw'] if tag=='fixed' else yaw0
            for i in range(start,start+15):
                r=b[i] if tag=='fixed' else a[i]
                ramp=[.025,.083,.168,.267,.366,.465,.564,.663,.762,.847,.915,.966,.992,1,1]
                yaw=r['yaw'] if tag!='spread' else yaw0+turn(yaw1-yaw0)*ramp[i-start]
                pts=project(r,yaw)
                row=[start,i,r['d'],math.dist(a[i]['p'],b[i]['p']),tag,yaw,turn(yaw-last),*[q for p in pts for q in p]]
                wr([round(q,4) if type(q)==float else q for q in row])
                z.append(row)
                last=yaw
            print(start,tag,'r',round(min(v[2] for v in z),1),'path',max(v[3] for v in z),'peak',round(max(abs(v[6]) for v in z),2),'after',round(abs(turn(z[-1][5]-z[7][5])),2),'rope',round(min(v[-2] for v in z)),round(max(v[-2] for v in z)),'margin',round(min(min(*v[7::2],1280-max(v[7::2]),*v[8::2],720-max(v[8::2])) for v in z)))
# Compare recorded paths, including the full residual after stopping rather than a fixed crop.
with (out/'opticRun.csv').open('w',newline='') as file:
    wr=csv.writer(file,lineterminator='\n').writerow
    wr(['start30','source','frame','radius','path30','face30','yaw','degSec','playerX','playerY','headX','headY','baseX','baseY','topX','topY','ropeX','ropeY'])
    for name,hz,tab in [('Wear3',30,a)]+[('Diag'+str(h),h,views(base/'Startup'/f'Diag{h}.log')) for h in [30,60]]:
        for start in (312,612,672):
            rows=[]
            m=hz//30
            for i in range(start*m,(start+30)*m):
                r=tab[i]
                ref=a[i//m] if i%m==m-1 else None
                row=[start,name,i,r['d'],math.dist(ref['p'],r['p']) if ref else -1,math.dist(ref['face'],r['face']) if ref else -1,r['yaw'],turn(r['yaw']-tab[i-1]['yaw'])*hz,*[x for pt in project(r,r['yaw']) for x in pt]]
                rows.append(row)
                wr([round(x,5) if type(x)==float else x for x in row])
            stop=next(k for k in range(len(rows)) if all(math.dist(tab[t[2]]['p'],tab[rows[k][2]]['p'])<.01 for t in rows[k:]))
            after=rows[stop+1:]
            print(name,start,'delta',round(max(x[4] for x in rows),4),round(max(x[5] for x in rows),4),'peak',round(max(abs(x[7]) for x in rows),2),'stop',rows[stop][2],'tail',round(sum(abs(x[7]) for x in after)/hz,2),'rope',round(min(x[-2] for x in rows)),round(max(x[-2] for x in rows)),'margin',round(min(min(*x[8::2],1280-max(x[8::2]),*x[9::2],720-max(x[9::2])) for x in rows)))
# On release only, test a causal no-backtrack gate for up to 75 ms.
# The real client must yield immediately to manual look, unlock, reset, or a changed target.
with (out/'opticGate.csv').open('w',newline='') as file:
    wr=csv.writer(file,lineterminator='\n').writerow
    wr(['start30','hz','frame','yaw','gated','degSec','ropeX','holdMs'])
    for hz in (30,60):
        tab=views(base/'Startup'/f'Diag{hz}.log')
        for start,sign in [(312,-1),(672,1)]:
            m=hz//30
            last=tab[start*m-1]['yaw']
            stamp=None
            for i in range(start*m,(start+30)*m):
                r=tab[i]
                yaw=r['yaw']
                if i>=start*m+1 and r['t']>tab[i-1]['t'] and stamp is None and r['t']-tab[start*m]['t']>.20 and math.dist(r['p'],tab[i-1]['p'])<.01:
                    stamp=r['t']
                dt=r['t']-stamp if stamp is not None else -1
                change=turn(yaw-last)
                hold=0<=dt<=.075 and sign*change<0
                new=last if hold else yaw
                wr([start,hz,i,yaw,new,round(turn(new-last)*hz,3),round(project(r,new)[-1][0],3),round(1000*dt,3) if hold else ''])
                if hold:print('hold',hz,i,last,round(dt*1000,2))
                last=new
