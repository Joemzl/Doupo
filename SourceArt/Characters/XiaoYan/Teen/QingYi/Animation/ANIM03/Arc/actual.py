"""UE-only foot evidence. Never count swing, plant transitions or resets as sustained sliding."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stance import *
def contact(file,hz,w):
    rows=read(file)
    step=None
    for s in file.read_text('utf8',errors='ignore').splitlines():
        g=re.search(r'M1Step clock=([\d.]+) phase=([\d.]+).*?blend=([\d.]+)',s)
        if g:step=list(map(float,g.groups()))
        j=re.search(r'M1Sample frame=(\d+)',s)
        if j:
            row=rows[int(j[1])]
            if step and abs(step[0]-row['t'])<.0001 and step[2]>.999:row['u']=step[1]
            step=None
    for r in [1,2,5,6]:
        result=[]
        for k,b in [('left','ballL'),('right','ballR')]:
            buf=[]
            def flush():
                if len(buf)<3 or (len(buf)-1)/hz<.049:return
                def xy(v):return [(x+y)*.5 for x,y in zip(v[k][:2],v[b][:2])]
                drift=max(math.dist(xy(buf[0]),xy(v)) for v in buf)
                result.append(drift)
                w([file.parent.name,hz,r,k,buf[0]['i'],buf[-1]['i'],round(buf[0]['d']),round(drift,4),min(v[k+'Z'] for v in buf),max(v[k+'Z'] for v in buf)])
            for v in rows.values():
                if v['r']!=r:continue
                ph=(v.get('u',-1)-(.5 if k=='left' else 0))%1
                good='u' in v and .0001<ph<.3332 and abs(v[k+'Z'])<.55 and abs(v[k][2]-v[b][2]-5.4)<.35 and v['input'][1]!=0
                if not good:
                    flush()
                    buf=[]
                else:buf.append(v)
            flush()
        print(hz,r,len(result),round(max(result,default=-1),4))
def check(file,hz,w):
    a=read(file)
    for frame,v in a.items():
        if frame==0:continue
        if v['r'] not in (1,2,4,14,15,16):continue
        prev=a[frame-1]
        if prev['r']!=v['r']:continue
        def dx(k):return math.dist(v[k][:2],prev[k][:2])
        w([file.parent.name,hz,frame,v['r'],*[round(n,4) for n in [dx('p'),v['d'],dx('left'),dx('right'),v['leftZ'],v['rightZ'],v['ballR'][2],v['right'][2],v['right'][2]-v['p'][2],v['hip'][2]]]])
        if (dx('p')>0 and v['r']>=14) or (hz==30 and frame in [25,85,190,191,192,193]):print(hz,frame,*[round(n,2) for n in [dx('p'),dx('left'),dx('right'),v['leftZ'],v['rightZ'],v['ballR'][2],v['right'][2]]])
if __name__=='__main__':
    with (out/'stepUE.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['case','fps','round','leg','first','last','r','drift','soleMin','soleMax'])
        for hz in [30,60]:contact(base/'Circle3'/f'C{hz}.log',hz,w)
    with (out/'edgeUE.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['case','fps','frame','round','travel','r','strideL','strideR','soleL','soleR','ballR','ankleR','ankleLocalR','hip'])
        check(base/'Wear3'/'Player.log',30,w)
        check(base/'R584'/'Wear60.log',60,w)
