import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from passmix import *
from rimprobe import aim,localyaw,local,toworld
from rim import read,dist,flat
import re
logs=Path('../CL-12/Saved/CL12/Wear05')
def trace(f):
 a=read(f)
 u=None
 for s in f.read_text('utf8',errors='ignore').splitlines():
  m=re.search(r'M1PassPhase clock=([\d.]+) phase=([\d.]+) circle=([\d.]+)',s)
  if m:u=list(map(float,m.groups()))
  j=re.search(r'M1Sample frame=(\d+)',s)
  if j:
    row=a[int(j[1])]
    if u and abs(u[0]-row['t'])<.0001:row['u'],row['blend']=u[1:]
    u=None
 return a


legs=[('left','ballL','_l'),('right','ballR','_r')]
def sources():
    for h in (30,60):
        rows=trace(logs/f'Side{h}.log')
        for n in range(1,7):
            r=[x for x in rows.values() if x['r']==n]
            if n<=4:
                i=next(t['i'] for t in r if t['i'] and not t['air'] and rows[t['i']-1]['air'])
                yield 'land',rows,i,h
                i=next(t['i'] for t in r if 0<=t.get('u',-1)<.065 and flat(t,'right') and t.get('blend',0)==0)
                yield 'diag',rows,i,h
            i=max(t['i'] for t in r if t['input'][1])
            yield 'stop',rows,i,h
    yield 'main',read(logs/'Run03.log'),157,30

def orient(t,d,tilt=True):
    q=localyaw(t,d)
    pitch=math.atan2(-d.z,d.xy.length)-math.atan2(5.4,12.4)
    if tilt:q=q@Quaternion((1,0,0),pitch)
    return q
def ground(q):
    a,b,c=[(q@Vec(v)).z for v in [(1,0,0),(0,1,0),(0,0,1)]]
    return .088*c+.057*abs(a)+max(.16*b,-.070*b)
idle=get('Idle',0)
apply(idle,[.58,.58])
rest={k:(P['foot'+suf].head.copy(),worldq('foot'+suf,idle)) for k,m,suf in legs}
def trial(mode,rows,i,h):
    origin=rows[i]
    low=min(legs,key=lambda z:origin[z[0]+'Z'])[0]
    sg=-1 if origin['input'][1]<0 else 1
    for j in range(round(.20*h)+1):
        t=rows[i+j]
        dt=j/h
        assert origin['r']==t['r']
        if mode=='land':p=get('RunHem04',(t['phase'] or 0)*.6)
        elif mode=='diag':p=sample('RunHem04',sg,t.get('u',0),.5)
        else:p=blend(free(1,sg,origin.get('u',.46)),idle,ease((dt-.058)/.142))
        if mode in ('land','diag'):
            p=p.copy()
            bone=P['pelvis'].bone
            p['pelvis']=(p['pelvis'][0],bone.matrix_local.to_quaternion().inverted()@(local(t,t['hip'])-bone.head_local))
        apply(p,[.58,.58])
        record={}
        for k,m,suf in legs:
            a,b=Vec(origin[k]),Vec(t[k])
            d,e=Vec(origin[m])-a,Vec(t[m])-b
            v=local(t,b)
            q=orient(t,e)
            held=False
            if mode=='land':
                if k=='left':
                    u=clamp((dt-.050)/.105)
                    w=ease(u)
                    v=local(t,a.lerp(b,w))
                    v.z+=.057*math.sin(math.pi*clamp((dt-.05)/.15))**2
                    q=orient(t,d,False).slerp(q,w)
                    held=dt<=.050
                else:
                    u=clamp(dt/.105)
                    v=local(origin,a).lerp(v,u)
                    q=orient(origin,d).slerp(q,u)
            elif mode=='diag':
                if k=='right':
                    u=1 if t.get('blend',0)>0 else clamp((t.get('u',1)-.177)/.147)
                    w=ease(u)
                    v=local(t,a.lerp(b,w))
                    v.z+=.032*math.sin(math.pi*u)**2
                    q=orient(t,d,False).slerp(q,w)
                    held=u==0
                # Do not apply any second ankle target during Circle.
                if t.get('blend',0)==0 and .29<t.get('u',0)<.55:
                    v.z+=.039*math.sin(math.pi*(t['u']-.29)/.26)**2
            else:
                start=local(origin,a)
                end,qend=rest[k]
                if k==low:
                    u=clamp((dt-.10)/.10)
                    start.z+=(.088-start.z)*ease(dt/.045)
                    v=start.lerp(end,ease(u))
                    q=orient(origin,d).slerp(orient(origin,d,False),ease(dt/.045)).slerp(qend,ease(u))
                    held=.045<=dt<=.10
                else:
                    u=clamp(dt/.10)
                    v=start.lerp(end,ease(u))
                    q=orient(origin,d).slerp(qend,ease(u))
                    held=dt>=.10
                v.z+=.044*math.sin(math.pi*u)**2
            v.z=max(v.z,ground(q))
            record[k]=(held,aim(p,suf,v,q))
        dressed(p)
        yield t,p,record

def test():
    with (out/'bridge.csv').open('w',newline='') as fp:
        wr=csv.writer(fp,lineterminator='\n').writerow
        wr(['case','hz','round','frame','leg','ageMs','plant','travel','oldSole','sole','oldToeStep','toeStep','oldDrift','drift','oldSpan','span','slack','boot','pant','kneeGap','oldBallX','oldBallY','newBallX','newBallY'])
        for mode,rows,i,h in sources():
            cache={}
            anchor={}
            result=[]
            for t,p,info in trial(mode,rows,i,h):
                dep=bpy.context.evaluated_depsgraph_get()
                def pairs(k):
                    a,b=[BVHTree.FromObject(obs[k+s],dep) for s in 'LR']
                    return len(a.overlap(b))
                hits=pairs('Boot_'),pairs('Trouser_')
                gap=(P['calf_l'].head-P['calf_r'].head).length*100
                span=(P['ball_l'].head-P['ball_r'].head).xy.length*100
                for k,m,suf in legs:
                    held,slack=info[k]
                    point=toworld(t,P['ball'+suf].head)
                    if held and k not in anchor:anchor[k]=point
                    z=float(xyz('Boot_'+m[-1])[:,2].min())*100
                    prev=rows[max(i,t['i']-1)]
                    row=[z,dist(t[m],prev[m]),dist(point,cache.get(k,point)),dist(t[m],rows[i][m]),dist(point,anchor.get(k,point)) if held else -1,dist(t['ballL'],t['ballR']),span,slack,*hits,gap]
                    wr([mode,h,t['r'],t['i'],k,round((t['i']-i)*1000/h,3),int(held),round(dist(t['p'],prev['p']),4),t[k+'Z'],*[round(x,4) for x in row],*t[m][:2],*[round(x,4) for x in point.xy]])
                    result.append(row)
                    cache[k]=point
            a=np.array(result)
            print(h,mode,i,'min sole/slack/knee',a[:,[0,7,10]].min(axis=0).round(2),'max step/drift/span/pairs',a[:,[2,4,6,8,9]].max(axis=0).round(3),flush=True)
if __name__=='__main__':test()
