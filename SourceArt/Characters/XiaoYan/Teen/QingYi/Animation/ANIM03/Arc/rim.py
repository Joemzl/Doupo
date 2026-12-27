from pathlib import Path
import csv,sys,math,re
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stance import *
def loadstep(h):
    file=base/'R584'/f'Step{h}.log'
    z=read(file)
    g=None
    for line in file.read_text('utf8',errors='ignore').splitlines():
        k=re.search('M1Step clock=(.+?) phase=(.+?) left=(.+?) radius=(.+?) blend=(.+?) rim=(.)',line)
        if k:g=list(map(float,k.groups()))
        k=re.search('M1Sample frame=(\\d+)',line)
        if k:
            t=z[int(k[1])]
            if g and abs(g[0]-t['t'])<1e-4:t.update(u=g[1],L=g[2],R=g[3],blend=g[4],rim=g[5])
            else:t.update(u=-1,L=-1,R=-1,blend=0,rim=0)
            g=None
    return z
def flat(t,side):
    return abs(t[side+'Z'])<=.55 and abs(t[side][2]-t['ball'+side[0].upper()][2]-5.4)<.35
def support(t,side):
    return t['u']>=0 and (t['u']-(.5 if side=='left' else 0))%1<=.33334
def xy(t,side):
    return tuple((x+y)*.5 for x,y in zip(t[side][:2],t['ball'+side[0].upper()][:2]))
def dist(a,b):return math.dist(a[:2],b[:2])

def jobs(h):
    z=loadstep(h)
    for i,t in z.items():
        if t['u']<0 or z[i-1]['u']>=0:continue
        if t['r'] in (1,2,5,6) or t['rim']:
            yield z,i,('wall' if t['rim'] else 'start'),(-1 if t['L'] else 1)
if __name__=='__main__':
    from actual import contact
    with (out/'rimUE.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['hz','frame','round','leg','u','circle','rim','nominal','flat','sole','toeZ','toeStep','ankleStep','hipZ','span','bodyStep'])
        for h in [30,60]:
            for z,i,job,sg in jobs(h):
                for j in range(i,i+round(.6*h)):
                    t,b=z[j],z[j-1]
                    for k,m in [('left','ballL'),('right','ballR')]:
                        w([h,j,t['r'],k,t['u'],t['blend'],t['rim'],int(support(t,k)),int(flat(t,k)),t[k+'Z'],t[m][2],*[round(n,4) for n in [dist(t[m],b[m]),dist(t[k],b[k]),t['hip'][2],dist(t['left'],t['right']),dist(t['p'],b['p'])]]])
                if job=='start':
                    a=i
                    b=i+round(h/30)
                    m='ballL' if sg>0 else 'ballR'
                    print(h,i,'start',m,*[round(k,3) for k in [dist(z[a][m],z[b][m]),z[a]['hip'][2]-z[b]['hip'][2],dist(z[b]['left'],z[b]['right'])]])
                else:
                    for a,b,k in ([(221,229,'ballR'),(219,222,'ballL'),(229,230,'ballR')] if h==30 else [(448,462,'ballR'),(438,450,'ballL')]):
                        print(h,a,b,k,round(dist(z[a][k],z[b][k]),3),round(dist(z[a]['p'],z[b]['p']),3),sum(support(z[j],'right' if k=='ballR' else 'left') for j in range(a,b+1)))
    with (out/'rimSteady.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['case','fps','round','leg','first','last','r','drift','soleMin','soleMax'])
        for h in [30,60]:contact(base/'R584'/f'Step{h}.log',h,w)
