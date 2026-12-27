"""Offline candidate. One target per ankle, preserving logged hip XYZ, body trajectory and sampling."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge import *
from rim import base as captures

def groups():
    for hz in (30,60):
        f=captures/'Bridge01'/f'Side{hz}.log'
        assert 'M1Run build=98a0239' in f.read_text('utf8',errors='ignore')
        z=trace(f)
        for n in (5,6):
            i=next(t['i'] for t in z.values() if t['r']==n and t['input'][1])-1
            yield 'start',z,i,hz
            if hz==60:
                # Midpoint sensitivity only. Interpolate logged hip and trajectory, never claim a 120 Hz run.
                mid={}
                for l in range(25):
                    src=z[i+l//2].copy()
                    if l%2:
                        dst=z[i+l//2+1]
                        for key in ['hip','p','left','right','ballL','ballR']:
                            src[key]=tuple((x+y)*.5 for x,y in zip(src[key],dst[key]))
                        for key in ['leftZ','rightZ']:src[key]=(src[key]+dst[key])*.5
                        src.update(input=dst['input'],u=l/48,blend=0)
                    src.update(i=i*2+l)
                    mid[src['i']]=src
                yield 'interpolated',mid,i*2,120

def plan(mode,z,i,hz):
    enter=z[i]
    sg=1 if z[i+1]['input'][1]>0 else -1
    plant='right' if sg>0 else 'left'
    endpose=free(1,sg,.5)
    apply(endpose,[.58,.58])
    goal={k:(P['foot'+suf].head.copy(),worldq('foot'+suf,endpose)) for k,m,suf in legs}
    for j in range(round(.20*hz)+1):
        t=z[i+j]
        assert enter['r']==t['r'] and not t['air']
        dt=j/hz
        if j:
            assert abs(t['u']-dt/.4)<1e-4 and t.get('blend',0)==0
            assert abs(dist(enter['p'],t['p'])-600*dt)<.01 and t['face']==enter['face']
        p=blend(idle,free(1,sg,t.get('u',0)),ease(dt/.11)).copy()
        bone=P['pelvis'].bone
        p['pelvis']=(p['pelvis'][0],bone.matrix_local.to_quaternion().inverted()@(local(t,t['hip'])-bone.head_local))
        apply(p,[.58,.58])
        info={}
        for k,m,suf in legs:
            a,b=Vec(enter[k]),Vec(t[k])
            d=Vec(enter[m])-a
            v=local(t,b)
            lock=0
            hold=(.050 if sg>0 else 1/30) if k==plant else 0
            u=clamp((dt-hold)/(.2-hold))
            home=local(enter,a)
            end,qend=goal[k]
            start=home.x+sg*6*hold
            span=.2-hold
            v.x=start+(end.x-start)*ease(u)+sg*6*span*u*(1-u)**2
            if k=='left':v.x-=sg*6*span*u*u*(1-u)
            if sg>0:
                v.x+=(-1 if k=='right' else 1)*.164*math.sin(math.pi*u)**2
            elif k==plant:
                # Leftward lead foot is also the next landing foot. Ease the peak in world space.
                ramp=.19
                f=(u*u/(2*ramp) if u<ramp else 1-ramp-(1-u)**2/(2*ramp) if u>1-ramp else u-.5*ramp)/(1-ramp)
                v.x=start+(end.x-start-sg*6*span)*f+sg*6*span*u
            v.y=home.y+(end.y-home.y)*ease(u)
            v.z=home.z+(end.z-home.z)*ease(u)+.087*math.sin(math.pi*u)**2
            q=orient(enter,d).slerp(qend,ease(u))
            if dt<=hold:
                v=local(t,a)
                lock=int(k==plant)
            v.z=max(v.z,ground(q))
            info[k]=(lock,aim(p,suf,v,q))
        dressed(p)
        yield t,info

def test():
    with (out/'shift.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['kind','hz','round','frame','side','ms','hold','flatBefore','oldSole','sole','oldStep','step','oldFromHold','fromHold','slack','gap','boots','pants','span','hipError','ballDelta','ankleDelta','kneeDelta'])
        for mode,z,i,hz in groups():
            last={}
            knees={}
            start={}
            data=[]
            for t,info in plan(mode,z,i,hz):
                dep=bpy.context.evaluated_depsgraph_get()
                def pairs(k):
                    a,b=[BVHTree.FromObject(obs[k+s],dep) for s in 'LR']
                    return len(a.overlap(b))
                boot,pant=pairs('Boot_'),pairs('Trouser_')
                gap=(P['calf_l'].head-P['calf_r'].head).length*100
                span=(P['ball_l'].head-P['ball_r'].head).xy.length*100
                hip=(toworld(t,P['pelvis'].head)-Vec(t['hip'])).length
                for k,m,suf in legs:
                    lock,slack=info[k]
                    point=toworld(t,P['ball'+suf].head)
                    if lock:start.setdefault(k,(t[m],point))
                    sole=float(xyz('Boot_'+m[-1])[:,2].min())*100
                    knee=toworld(t,P['calf'+suf].head)
                    ankle=toworld(t,P['foot'+suf].head)
                    row=[sole,dist(t[m],z[max(i,t['i']-1)][m]),dist(point,last.get(k,point)),
                        dist(t[m],start[k][0]) if lock else -1,dist(point,start[k][1]) if lock else -1,slack,gap,boot,pant,span,hip,math.dist(point,t[m]),math.dist(ankle,t[k]),math.dist(knee,knees.get(k,knee))]
                    knees[k]=knee
                    w([mode,hz,t['r'],t['i'],k,round(1000*(t['i']-i)/hz,2),lock,int(flat(t,k)),t[k+'Z'],*[round(x,4) for x in row]])
                    last[k]=point
                    data.append(row)
            a=np.array(data)
            assert a[:,5].min()>.3 and a[:,0].min()>-.01 and a[:,7:9].max()==0
            assert a[:,10].max()<.001 and a[-2:,11:13].max()<.02 and a[:,4].max()<.005
            print(mode,hz,i,'sole,slack,knee,span',a[:,[0,5,6,9]].min(axis=0).round(2),'step,drift,boot,pant,hip',a[:,[2,4,7,8,10]].max(axis=0).round(3),flush=True)
if __name__=='__main__':test()
